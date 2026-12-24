"""The other two kinds of rule: a word for a word, and shortened writing. Do rules learned on some pages read on pages they never saw?

    python voynich/tools/read-words.py FOLDER word LANGUAGE BOOK [BOOK ...] [--way=AB] [--starts=4] [--out=TABLE.tsv]      FOLDER as in texts_all.py
    python voynich/tools/read-words.py FOLDER short:RULE LANGUAGE BOOK [BOOK ...] [--way=AB] [--starts=4] [--out=TABLE.tsv]

word: every different word of the book stands for a word of LANGUAGE, and several can stand for the same one. The solver knows only how the 300
commonest words of the language follow each other, two at a time, counted on a part of the Bible the test messages were not taken from; every
other word is "some other word". It gives each word of the book one of those 301 so that the learning pages read as much like the language
as they can (as read-hidden.py does for letters). A word found once on the learning pages is "some other word".

short:RULE: every sign of the book stands for a letter, and the words are LANGUAGE shortened by RULE: cut (the first three letters and the last),
novowel (the first letter and the consonants after it) or cappelli (the scribes' marks in sources/cappelli/rules.tsv, each mark a sign). The solver
knows how the signs of the shortened language follow each other four at a time, spaces counted. A space is known to be a space.

Every fifth page is kept back and read with what was learned on the rest. For each book: how much better than chance the pages kept back read,
in bits a word or a sign, and for a book made here the share read right. BOOK is a file in the skribe's layout, ZL or IT for the Voynich's two
typed copies, or hide:WAYS[:jumbled], a book made here that hides LANGUAGE under the rule tried, with WAYS words for each word (or signs for
each letter), in the Voynich's own pages and lines; jumbled has the message's words (or signs) in random order.
"""
import collections, importlib, math, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
RH = importlib.import_module("read-hidden")
SC, T = RH.SC, RH.T
TOP = 300


def bible(folder, lang):
    T.cut.__defaults__ = (400000,)
    return [re.sub(r"[\W\d_]", "", w) for page in T.bible(folder)["Bible, " + lang] for l in page for w in l]


def shapes(book, way):
    g = SC.voynich(book) if book in ("ZL", "IT") else SC.named(pathlib.Path(book))
    return [g[p] for p in g if p in T.DEV and T.CUR[p] in way]


def split(P):
    """Words of the learning pages and of every fifth page, kept back, with a line end marked None."""
    flat = lambda Q: [w for page in Q for l in page for w in list(l) + [None]]
    return flat([p for i, p in enumerate(P) if i % 5 != 4]), flat([p for i, p in enumerate(P) if i % 5 == 4])


def fill(P, items):
    """The Voynich's pages and lines with other words in them."""
    it = iter(items)
    return [[[next(it) for _ in l] for l in page] for page in P]


# ---- a word for a word

def word_language(words):
    top = [w for w, _ in collections.Counter(words).most_common(TOP)]
    ix = {w: i for i, w in enumerate(top)}
    K = TOP + 1  # the last is "some other word"
    x = np.array([ix.get(w, TOP) for w in words])
    one = np.bincount(x, minlength=K) / len(x)
    C = np.zeros((K, K))
    np.add.at(C, (x[:-1], x[1:]), 1)
    two = (C + 5 * one[None]) / (C.sum(1, keepdims=True) + 5)
    L = np.zeros((K + 1, K + 1))  # the last row and column are a blank, which is not scored
    L[:K, :K] = np.log2(two)
    L[K, :K] = np.log2(one)
    return ix, L, np.log2(one)


def solve_words(w, V, L, L1, seed, steps=(20, 60, 150, 400, 10 ** 9), hold=2.0):
    """One of the 301 for each of V words, so the stream w reads as well as it can; -1 in w is a line end. Words found once are 'other'."""
    K = len(L1)
    r = np.random.default_rng(seed)
    w = np.concatenate([[V], np.where(w < 0, V, w), [V]])
    where = [np.flatnonzero(w == v) for v in range(V)]
    order = sorted((v for v in range(V) if len(where[v]) > 1), key=lambda v: -len(where[v]))
    a = np.full(V + 1, K)
    for v in range(V):
        if len(where[v]) == 1:
            a[v] = K - 1
    x = a[w]
    have = np.bincount(x, minlength=K + 1).astype(float)
    share, total = 2.0 ** L1, float((w < V).sum())

    def best(v, temp):
        P = where[v]
        sc = L[x[P - 1], :K].sum(0) + L[:K, x[P + 1]].sum(1)
        have[a[v]] -= len(P)
        sc = sc + len(P) * np.log2(len(P) / (have[:K] + len(P)))  # a word that shares its meaning with others has to be picked among them each time
        sc = sc - hold * len(P) * np.log2(np.maximum(1, (have[:K] + len(P)) / (total * share)))  # a meaning used more than the language uses it costs
        if temp > 0:
            p = np.exp((sc - sc.max()) * math.log(2) / temp)
            c = r.choice(K, p=p / p.sum())
        else:
            c = int(sc.argmax())
        a[v] = c
        x[P] = c
        have[c] += len(P)

    done = 0
    for si, n in enumerate(steps):
        n = min(n, len(order))
        for v in order[done:n]:
            best(v, 0)
        sweeps = 60 if si == 0 else 12
        for sweep in range(sweeps):
            temp = (2.0 if si == 0 else .5) * max(0.0, 1 - sweep / (sweeps - 3))
            for v in order[:n]:
                best(v, temp)
        done = n
        if n == len(order):
            break
    return a[:V], float(L[x[:-1], x[1:]].mean())


def solve_one(w, V, L, L1, seed, M=400, rounds=1500000):
    """One way to write each word: the M commonest words of the book each get a different one of the 300, or 'other', and the rest are
    'other'. Starts with the commonest for the commonest, then trades two at a time and keeps a trade that reads better, with less and
    less chance of keeping a worse one. Returns a meaning for each of V words and the score."""
    K = len(L1)
    r = np.random.default_rng(seed)
    cnt = np.bincount(w[w >= 0], minlength=V)
    top = np.argsort(-cnt, kind="stable")[:M]
    top = top[cnt[top] > 1]
    M = len(top)
    ix = np.full(V + 1, M)
    ix[top] = np.arange(M)
    s = np.where(w < 0, M + 1, ix[np.where(w < 0, 0, w)])  # M: every other word, M + 1: a line end
    B = np.zeros((M + 2, M + 2))
    np.add.at(B, (s[:-1], s[1:]), 1)
    n = np.append(cnt[top], cnt.sum() - cnt[top].sum()).astype(float)
    a = np.append(np.full(M, K - 1), [K - 1, K])  # everything is 'other' until its turn comes

    def emit(a):
        other = a[:M + 1] == K - 1
        return float((n[other] * np.log2(n[other] / n[other].sum())).sum())

    def part(a, ij):
        """The part of the score that the words ij touch: their rows, and their columns outside those rows."""
        rows = (B[ij] * L[a[ij]][:, a]).sum()
        cols = B[:, ij] * L[a][:, a[ij]]
        return float(rows + cols.sum() - cols[ij].sum())

    cur = best = float((B * L[np.ix_(a, a)]).sum()) + emit(a)
    keep = a.copy()
    used = np.zeros(K + 1, bool)
    used[a[:M]] = True
    used[K - 1] = False
    stages = [m for m in (15, 30, 60, 120, 240) if m < M] + [M]  # the commonest words first, the rest left as 'other'
    for it in range(rounds):
        st = it * len(stages) // rounds
        m = stages[st]
        temp = 30.0 * (1 - (it * len(stages) / rounds - st)) ** 2
        i = int(r.integers(m))
        if r.random() < .7:  # trade with a word about as common
            j = int(np.clip(i + r.integers(-12, 13), 0, m - 1))
            if j == i or a[i] == a[j]:
                continue
            ij, new = np.array([i, j]), (a[j], a[i])
        else:  # take a meaning nobody has, or 'other'
            if r.random() < .3:
                c = K - 1
            else:
                c = int(np.clip(i + r.integers(-40, 41), 0, K - 2))
                if used[c]:
                    continue
            if c == a[i]:
                continue
            ij, new = np.array([i]), (c,)
        old = a[ij].copy()
        before = part(a, ij) + emit(a)
        a[ij] = new
        d = part(a, ij) + emit(a) - before
        if d > 0 or (temp > 0 and r.random() < math.exp(d * math.log(2) / temp)):
            cur += d
            used[old] = False
            used[a[ij]] = True
            used[K - 1] = False
            if cur > best:
                best, keep = cur, a.copy()
        else:
            a[ij] = old
    out = np.full(V, K - 1)
    out[top] = keep[:M]
    return out, best


def word_reads(x, L, L1):
    """Bits a word that the word before helps, over places where the word read is one of the 300."""
    K = len(L1)
    ok = (x[1:] < K - 1) & (x[:-1] < K)
    return (float((L[x[:-1], x[1:]] - L1[np.minimum(x[1:], K - 1)])[ok].mean()) if ok.any() else 0.0), int(ok.sum())


def word_rule(folder, lang, book, way, starts, many=False):
    words = bible(folder, lang)
    ix, L, L1 = word_language(words[60000:])
    K = TOP + 1
    key = None
    if book.startswith("hide:"):
        _, n, *j = book.split(":")
        P0 = shapes("ZL", way)
        msg = words[:sum(len(l) for page in P0 for l in page)]
        if j:
            msg = msg[:]
            random.Random(5).shuffle(msg)
        r, c = random.Random(7), collections.Counter(msg)
        P = fill(P0, [(m, r.randrange(int(n)) if c[m] >= 2 * int(n) else 0) for m in msg])
        key = lambda w: ix.get(w[0], TOP)
        name = f"{lang} hidden a word for a word, {n} " + ("way" if n == "1" else "ways") + (", jumbled" if j else "")
    else:
        P, name = shapes(book, way), {"ZL": "Voynich", "IT": "Voynich, second typed copy"}.get(book, pathlib.Path(book).stem)
    learn, rest = split(P)
    ids = {}
    w = np.array([-1 if v is None else ids.setdefault(v, len(ids)) for v in learn])
    a = max(((solve_words if many else solve_one)(w, len(ids), L, L1, s) for s in range(starts)), key=lambda q: q[1])[0]
    rd = lambda S: np.array([K if v is None else (a[ids[v]] if v in ids else K - 1) for v in S])
    xl, xr = rd(learn), rd(rest)
    row = [lang, name, "a word for a word, " + ("several ways to write each" if many else "one way to write each"), way, sum(v is not None for v in learn), sum(v is not None for v in rest), len(ids), f"{word_reads(xl, L, L1)[0]:.3f}", f"{word_reads(xr, L, L1)[0]:.3f}", word_reads(xr, L, L1)[1]]
    top = sorted(ix, key=ix.get) + ["_"]
    show = " ".join(top[i] for i in xr[:40] if i < K)
    if key:
        kl, kr = (np.array([K if v is None else key(v) for v in S]) for S in (learn, rest))
        ok = kr < TOP
        row += [f"{(xl == kl)[kl < TOP].mean():.3f}", f"{(xr == kr)[ok].mean():.3f}", f"{word_reads(kr, L, L1)[0]:.3f}", show, " ".join(top[i] for i in kr[:40] if i < K)]
    else:
        row += ["", "", "", show, ""]
    return row


# ---- shortened writing

def shorten(rule):
    if rule == "cut":
        return lambda w: [w] if len(w) < 5 else [w[:3] + w[-1]]
    if rule == "novowel":
        return lambda w: [w[:1] + re.sub(r"[aeiouyäöüàèéìòù]", "", w[1:])]
    if rule == "cappelli":
        AB = importlib.import_module("abbreviate")
        rs, memo = AB.rules(), {}
        def f(w):
            if w not in memo:
                memo[w] = AB.abbreviate(w, rs)
            return [memo[w]]
        return f
    if rule == "none":
        return lambda w: [w]
    raise SystemExit("no such rule: " + rule)


def short_rule(folder, lang, rule, book, way, starts):
    cutw = shorten(rule)
    words = [x for w in bible(folder, lang) if w for x in cutw(w) if x]
    names, Ls, L1 = RH.tables([c for w in words[60000:] for c in w + " "])
    K, sp = len(names), names.index(" ")
    key = None
    if book.startswith("hide:"):
        _, n, *j = book.split(":")
        P0 = shapes("ZL", way)
        msg = words[:sum(len(l) for page in P0 for l in page)]
        if j:
            cs = [c for m in msg for c in m]
            random.Random(5).shuffle(cs)
            it = iter(cs)
            msg = ["".join(next(it) for _ in m) for m in msg]
        r = random.Random(7)
        P = fill(P0, [tuple((c, r.randrange(int(n))) for c in m) for m in msg])
        key = lambda s: names.index(s[0]) if s[0] in names else -2
        name = f"{lang} shortened ({rule}), {n} " + ("sign" if n == "1" else "signs") + " a letter" + (", jumbled" if j else "")
    else:
        P, name = shapes(book, way), {"ZL": "Voynich", "IT": "Voynich, second typed copy"}.get(book, pathlib.Path(book).stem)
    learn, rest = split(P)
    ids = {" ": 0}
    stream = lambda S: [s for v in S if v is not None for s in list(v) + [" "]]
    sl, sr = stream(learn), stream(rest)
    w = np.array([ids.setdefault(s, len(ids)) for s in sl])
    a = max((RH.solve(w, len(ids), Ls, K, s, 2.0 ** L1, fixed={0: sp}) for s in range(starts)), key=lambda q: q[1])[0]
    xl = a[w]
    xr = np.array([a[ids[s]] if s in ids else -1 for s in sr])
    xl = np.where(xl == K, -1, xl)
    xr = np.where(xr == K, -1, xr)
    L = Ls[2]
    row = [lang, name, "shortened writing: " + rule, way, sum(v is not None for v in learn), sum(v is not None for v in rest), len(ids) - 1, f"{RH.reads(xl, L, L1)[0]:.3f}", f"{RH.reads(xr, L, L1)[0]:.3f}", RH.reads(xr, L, L1)[1]]
    show = "".join(names[i] if i >= 0 else "_" for i in xr[:150])
    if key:
        kl, kr = (np.array([sp if s == " " else key(s) for s in S]) for S in (sl, sr))
        row += [f"{(xl == kl)[kl != sp].mean():.3f}", f"{(xr == kr)[kr != sp].mean():.3f}", f"{RH.reads(kr, L, L1)[0]:.3f}", show, "".join(s if s == " " else s[0] for s in sr[:150])]
    else:
        row += ["", "", "", show, ""]
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(a[2:].split("=") for a in sys.argv[1:] if a.startswith("--"))
    head = ("read as", "book", "rule tried", "pages", "words learned on", "words kept back", "different words or signs", "reads, learning pages", "reads, pages kept back", "places scored", "right, learning", "right, kept back", "reads if read right", "the start of the pages kept back, as read", "what it really says")
    out = pathlib.Path(opt["out"]) if "out" in opt else None
    if out and not out.exists():
        out.write_text("# written by tools/read-words.py\n" + "\t".join(head) + "\n", encoding="utf-8", newline="\n")
    print(*head, sep="\t")
    for book in args[3:]:
        way, starts = opt.get("way", "AB"), int(opt.get("starts", 4))
        row = word_rule(args[0], args[2], book, way, starts, args[1] == "words") if args[1] in ("word", "words") else short_rule(args[0], args[2], args[1].split(":")[1], book, way, starts)
        row = [str(x) for x in row]
        print(*row, sep="\t", flush=True)
        if out:
            with open(out, "a", encoding="utf-8", newline="\n") as f:
                f.write("\t".join(row) + "\n")


if __name__ == "__main__":
    main()
