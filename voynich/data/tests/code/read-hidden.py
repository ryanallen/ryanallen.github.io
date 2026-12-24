"""Work out rules that turn a book's words into letters, and see if they read on pages the rules never saw.

    python voynich/tools/read-hidden.py FOLDER LANGUAGE BOOK [BOOK ...] [--way=B] [--starts=2] [--parts=2] [--tries=6] [--out=TABLE.tsv]     FOLDER as in texts_all.py

The rule tried here is the simplest one: every word stands for a letter, and many words can stand for the same letter. The solver knows only how
the letters of LANGUAGE follow each other, four at a time, counted on a part of the Bible the test messages were not taken from. It gives each
word a letter so that the pages it learns on read as much like the language as they can (each word in turn takes the letter that fits best, with
less and less chance of a worse one, the commonest words first, and a letter used more often than the language uses it costs), on the first four fifths of the pages written one way. Then the last fifth is read
with those letters. A word the solver never saw is left blank.

For each book: how much better than chance the learning pages read, and the pages kept back, in bits a letter (how much knowing the three
letters before helps to guess a letter, over knowing only how common it is; hidden German read right gives about 0.6 on the pages kept back, nonsense 0 or less). For a
book with a known message (keys.json beside it): the share of letters right on the pages kept back, among words the solver had seen.
BOOK is a file in the skribe's layout, ZL or IT for the Voynich's two typed copies, or two:LANGUAGE:CHOICES[:jumbled], a book written here that
hides the language two letters to a word (part-codes.py) with that many starts and ends for each letter. With --parts=2 the rule tried is two
letters to a word: every word is a start and an end, each standing for a letter, and where each word is cut is found while reading (two_letters).
With --out each row is added to that table.
"""
import collections, importlib, json, math, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
SC, PC = importlib.import_module("parts-sort-scribes"), importlib.import_module("part-codes")
T = SC.T
N = 4


def language(folder, lang):
    """Letters of the language and a table of how likely each is after the three before it."""
    T.cut.__defaults__ = (400000,)
    if lang == "German verse":  # the 34 medieval German poems with real lines (texts_all.rem), for the owner's question of 24 December 2026
        s = [c for k, P in T.rem(folder).items() if k[0] == "V" for page in P for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)]
        return tables(s[110000:])  # the first 110,000 letters are kept for the hidden book, which needs two letters for every Voynich word
    s = [c for page in T.bible(folder)["Bible, " + lang] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][60000:]
    return tables(s)


def tables(s):
    """The same for any stream of symbols."""
    names = [c for c, n in collections.Counter(s).most_common() if n >= 20]
    K, ix = len(names), {c: i for i, c in enumerate(names)}
    x = np.array([ix[c] for c in s if c in ix])
    tabs = []
    for n in range(1, N + 1):
        C = np.full((K,) * n, .01)
        np.add.at(C, tuple(x[i:len(x) - n + 1 + i] for i in range(n)), 1)
        tabs.append(C / C.sum(-1, keepdims=True))
    def full(*q):
        """The table with one more letter, a blank: a blank is not scored, and a letter after a blank is scored on what is known before it."""
        mix = [q[0] * tabs[0]]
        mix.append(mix[0][None] + q[1] * tabs[1])
        mix.append(mix[1][None] + q[2] * tabs[2])
        mix.append(mix[2][None] + q[3] * tabs[3])
        for n in range(4):  # each order alone must add to one
            mix[n] = mix[n] / mix[n].sum(-1, keepdims=True)
        E = np.zeros((K + 1,) * 4)
        E[:K, :K, :K, :K] = np.log2(mix[3])
        E[K, :K, :K, :K] = np.log2(mix[2])
        E[:, K, :K, :K] = np.log2(mix[1])[None]
        E[:, :, K, :K] = np.log2(mix[0])[None, None]
        return E
    # the search starts on pairs of letters, then threes, then fours: with all four from the start it hides in rare letters
    return names, [full(.3, .7, 0, 0), full(.1, .3, .6, 0), full(.05, .15, .3, .5)], np.log2(tabs[0])


def front_off(P):
    """Take the first letter off every line-first word that is never seen inside a line but is a word seen inside a line without that
    letter (line-openers.py, line-front-off.py): the letter the Voynich puts on the front of a line."""
    inside = collections.Counter(tuple(w) for _, pg in P for l in pg for w in l[1:])
    fix = lambda l: [l[0][1:]] + list(l[1:]) if l and inside[tuple(l[0])] == 0 and len(l[0]) > 1 and inside[tuple(l[0][1:])] > 0 else l
    return [(p, [fix(l) for l in pg]) for p, pg in P]


def pages(book, way):
    """A book named ZL-off or IT-off is that typed copy with the letter on the front of a line taken off (front_off)."""
    off = book.endswith("-off")
    book = book[:-4] if off else book
    g = SC.voynich(book) if book in ("ZL", "IT") else SC.named(pathlib.Path(book))
    P = [(p, g[p]) for p in g if p in T.DEV and T.CUR[p] and T.CUR[p] in way]  # way: A, B or AB for both
    return front_off(P) if off else P


def key_of(book, way):
    """The hidden letter behind each word of the working pages written this way, if the book has a key."""
    f = pathlib.Path(book)
    if book.replace("-off", "") in ("ZL", "IT") or not (f.parent / "keys.json").exists():
        return None
    key = json.loads((f.parent / "keys.json").read_text(encoding="utf-8")).get(f.stem)
    if not key:
        return None
    out, at = [], 0
    for t in f.read_text(encoding="utf-8").splitlines():
        q = re.match(r"<([^.>]+)\.[^>]*>\s*(.*)", t)
        if q:
            ws = [w for w in re.split(r"[.]|<->", re.sub(r"<[%$]>", "", q[2])) if w]
            if q[1] in T.DEV and T.CUR[q[1]] == way:
                out += key[at:at + len(ws)]
            at += len(ws)
    return out


def solve(w, V, Ls, K, seed, share, steps=(40, 100, 250, 600, 1500, 10 ** 9), hold=1.0, spread=0.0, heat=1.0, kind=None, blank=(), fixed=None):
    """A letter for each of V words, so the stream w reads as well as it can. The commonest words are worked out first with the rest left
    blank, then more are let in, step by step. Returns the letters and the score in bits a letter."""
    r = np.random.default_rng(seed)
    where = [np.flatnonzero(w == v) for v in range(V)]
    fixed = fixed or {}  # words whose letter is known from the start (a space)
    order = sorted((v for v in range(V) if v not in blank and v not in fixed and len(where[v])), key=lambda v: -len(where[v]))  # blank: words that never get a letter
    a = np.full(V, K)
    for v, c in fixed.items():
        a[v] = c
    x = a[w]
    off = np.arange(N)
    kind = np.zeros(V, int) if kind is None else kind  # starts and ends are each held to the language's letters, apart
    have = np.zeros((kind.max() + 1, K + 1))  # words of the stream that read as each letter so far
    for v in range(V):
        have[kind[v], a[v]] += len(where[v])

    def best(v, L, temp):
        P = where[v]
        S = np.unique(np.clip((P[:, None] - off[None]).ravel(), 0, len(x) - N))
        W = x[S[:, None] + off[None]]
        M = w[S[:, None] + off[None]] == v
        Wc = np.where(M[None], np.arange(K)[:, None, None], W[None])
        sc = L[Wc[..., 0], Wc[..., 1], Wc[..., 2], Wc[..., 3]].sum(1)
        h = have[kind[v]]
        h[a[v]] -= len(P)
        known = h.sum() - h[K]  # a letter already used more than the language uses it costs, one used less is helped
        sc = sc - hold * len(P) * np.log2((h[:K] + len(P) + 1) / ((known + len(P) + K) * share))
        if temp > 0:
            p = np.exp((sc - sc.max()) * math.log(2) / (temp * heat * len(P) ** spread))
            c = r.choice(K, p=p / p.sum())
        else:
            c = int(sc.argmax())
        a[v] = c
        x[P] = c
        h[c] += len(P)

    done = 0
    for si, n in enumerate(steps):
        n = min(n, len(order))
        for v in order[done:n]:  # a newcomer takes the letter that fits what is already there
            best(v, Ls[0 if si == 0 else 2], 2.0 if si == 0 else 0)
        sweeps = 45 if si == 0 else 9
        for sweep in range(sweeps):
            stage = min(2, sweep * 3 // sweeps)
            per = sweeps // 3
            temp = (1.5 if si == 0 else .5) * max(0.0, 1 - (sweep % per) / max(1, per - 2))
            for v in order[:n]:
                best(v, Ls[stage], temp)
        done = n
        if n == len(order):
            break
    L = Ls[2]
    return a, float(L[x[:-3], x[1:-2], x[2:-1], x[3:]].mean())


def shake(w, V, Ls, K, a, seed, share, rounds=60, part=.33, hold=1.0, kind=None, blank=()):
    """Keep the best answer, give a part of its words no letter, let each take the letter that fits best, and keep the result if the whole
    stream reads better. Returns the letters and the score."""
    r = np.random.default_rng(seed)
    L, off = Ls[2], np.arange(N)
    where = [np.flatnonzero(w == v) for v in range(V)]
    order = sorted((v for v in range(V) if v not in blank and len(where[v])), key=lambda v: -len(where[v]))
    kind = np.zeros(V, int) if kind is None else kind

    def score(x, have):
        s = float(L[x[:-3], x[1:-2], x[2:-1], x[3:]].sum())
        for h in have:
            q = h[:K] / max(1, h[:K].sum())
            s -= hold * h[:K].sum() * float((q[q > 0] * np.log2(q[q > 0] / share[q > 0])).sum())
        return s

    def fit(a, x, have, vs):
        for v in vs:
            P = where[v]
            if not len(P):
                continue
            S = np.unique(np.clip((P[:, None] - off[None]).ravel(), 0, len(x) - N))
            W = x[S[:, None] + off[None]]
            M = w[S[:, None] + off[None]] == v
            Wc = np.where(M[None], np.arange(K)[:, None, None], W[None])
            sc = L[Wc[..., 0], Wc[..., 1], Wc[..., 2], Wc[..., 3]].sum(1)
            h = have[kind[v]]
            h[a[v]] -= len(P)
            known = h.sum() - h[K]
            sc = sc - hold * len(P) * np.log2((h[:K] + len(P) + 1) / ((known + len(P) + K) * share))
            a[v] = int(sc.argmax())
            x[P] = a[v]
            h[a[v]] += len(P)

    a = a.copy()
    x = a[w]
    have = np.zeros((kind.max() + 1, K + 1))
    for v in range(V):
        have[kind[v], a[v]] += len(where[v])
    best = score(x, have)
    for _ in range(rounds):
        b, y, h = a.copy(), x.copy(), have.copy()
        loose = [v for v in order if r.random() < part]
        for v in loose:
            h[kind[v], b[v]] -= len(where[v])
            h[kind[v], K] += len(where[v])
            b[v] = K
            y[where[v]] = K
        fit(b, y, h, loose)
        for _ in range(3):
            fit(b, y, h, order)
        s = score(y, h)
        if s > best:
            a, x, have, best = b, y, h, s
    return a, float(L[x[:-3], x[1:-2], x[2:-1], x[3:]].mean())


def reads(x, L, L1):
    """Bits a letter that the three letters before help, over places where all four are known (-1 is a blank)."""
    ok = (x[:-3] >= 0) & (x[1:-2] >= 0) & (x[2:-1] >= 0) & (x[3:] >= 0)
    if not ok.any():
        return 0.0, 0
    a, b, c, d = x[:-3][ok], x[1:-2][ok], x[2:-1][ok], x[3:][ok]
    return float((L[a, b, c, d] - L1[d]).mean()), int(ok.sum())


def two_letters(words, cut, Ls, L1, K, seed, rounds=10, tries=6):
    """Two letters to a word, the cut found while reading. words: every word as a tuple of signs; the first `cut` are learned on. A rough cut
    first (each word cut where its start and its end are found in the most different words), then the letters, then every word is cut again
    where the letters around it fit best among the starts and ends in use, and the letters are shaken and settled; that goes round. Starts
    and ends are each held to the language's mix of letters, apart: without that the search reads every end as e or n. A word of one sign
    is a start with a blank after it. Returns the letters read on the learning words and on the rest (2 a word, -1 a blank)."""
    L, share = Ls[2], 2.0 ** L1
    learn = words[:cut]
    W = collections.Counter(w for w in learn if len(w) > 1)
    A, B = collections.Counter(), collections.Counter()
    for w in W:
        for i in range(1, len(w)):
            A[w[:i]] += 1 / (len(w) - 1)
            B[w[i:]] += 1 / (len(w) - 1)
    for _ in range(20):
        at = {w: max(range(1, len(w)), key=lambda i: (A[w[:i]] * B[w[i:]], A[w[:i]] + B[w[i:]])) for w in W}
        A, B = collections.Counter(), collections.Counter()
        for w, i in at.items():
            A[w[:i]] += 1
            B[w[i:]] += 1
    cur = [at[w] if len(w) > 1 else 1 for w in learn]

    def local(x, j, a, b):
        seg = x[2 * j - 3:2 * j + 5].copy()
        seg[3], seg[4] = a, b
        return L[seg[:-3], seg[1:-2], seg[2:-1], seg[3:]].sum()

    def fitted(x, ws, cur, ls, le, cs, ce):
        """Each word cut where the letters fit best, among starts and ends that have letters. x is padded with 4 blanks at each side."""
        for j, w in enumerate(ws):
            best = None
            for i in range(1, len(w)):
                if w[:i] in ls and w[i:] in le:
                    s = local(x, j + 2, ls[w[:i]], le[w[i:]]) + .5 * (math.log2(cs[w[:i]] + 1) + math.log2(ce[w[i:]] + 1))
                    if best is None or s > best[0]:
                        best = (s, i)
            if len(w) == 1 and w in ls:
                best = (0, 1)
            if best:
                cur[j] = best[1]
                x[2 * j + 4], x[2 * j + 5] = ls[w[:cur[j]]], le[w[cur[j]:]] if len(w) > 1 else K
            elif cur[j] is None:
                x[2 * j + 4], x[2 * j + 5] = K, K
        return x

    ls, le = {}, {}
    for rnd in range(rounds):
        stream = [p for w, c in zip(learn, cur) for p in ((("s", w[:c]), ("e", w[c:])) if len(w) > 1 else (("s", w), ("none", ())))]
        ids = {("none", ()): 0}
        wv = np.array([ids.setdefault(v, len(ids)) for v in stream])
        kd = np.array([{"none": 0, "s": 0, "e": 1}[v[0]] for v in ids])
        if rnd == 0:
            a = max((solve(wv, len(ids), Ls, K, seed * 100 + s, share, spread=.5, kind=kd, blank=(0,)) for s in range(tries)), key=lambda q: q[1])[0]  # the first read is chancy, so the best of several
        else:  # keep the letters the pieces had, and only shake them
            a0 = np.array([K if v[0] == "none" else (ls if v[0] == "s" else le).get(v[1], 0) for v in ids])
            a, _ = shake(wv, len(ids), Ls, K, a0, seed + rnd, share, rounds=12, part=.15, kind=kd, blank=(0,))
        a[0] = K
        ls = {v[1]: int(a[i]) for v, i in ids.items() if v[0] == "s"}
        le = {v[1]: int(a[i]) for v, i in ids.items() if v[0] == "e"}
        cs = collections.Counter(w[:c] for w, c in zip(learn, cur))
        ce = collections.Counter(w[c:] for w, c in zip(learn, cur) if len(w) > 1)
        x = np.concatenate([np.full(4, K), a[wv], np.full(4, K)])
        x = fitted(x, learn, cur, ls, le, cs, ce)
    rest = words[cut:]
    y, rc = np.full(2 * len(rest) + 8, K), [None] * len(rest)
    for _ in range(3):  # the pages kept back, read with the starts and ends learned: left to right, then twice more with both neighbors known
        y = fitted(y, rest, rc, ls, le, cs, ce)
    out = lambda z: np.where(z[4:-4] == K, -1, z[4:-4])
    return out(x), out(y)


def hidden(folder, lang, n, way):
    """A book that hides LANGUAGE two letters to a word, with n starts and n ends for each letter, copying the Voynich pages written this way."""
    T.cut.__defaults__ = (400000,)
    V = [g for _, g in pages("ZL", way)]
    need = max(18000, 2 * sum(len(l) for page in V for l in page))  # two letters for every word of the pages copied
    if lang == "German verse":
        s = [c for k, P in T.rem(folder).items() if k[0] == "V" for page in P for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][:need]
    else:
        s = [c for page in T.bible(folder)["Bible, " + lang] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][:need]
    return PC.tuned(PC.kit(V), [s[i:i + 2] for i in range(0, len(s), 2)], n, 1, True), s


def one(book, way, names, Ls, L1, starts, two, folder, tries=6):
    if book.startswith("two:"):  # two:LANGUAGE:CHOICES[:jumbled]
        _, lang, n, *j = book.split(":")
        P, key = hidden(folder, lang, int(n), way)
        if j:
            key = key[:]
            random.Random(5).shuffle(key)
            P, key = PC.tuned(PC.kit([g for _, g in pages("ZL", way)]), [key[i:i + 2] for i in range(0, len(key), 2)], int(n), 1, True), key
        name = f"{lang} hidden two letters to a word, {n} choices" + (", jumbled" if j else "")
    else:
        P, key, name = [g for _, g in pages(book, way)], key_of(book, way), {"ZL": "Voynich", "IT": "Voynich, second typed copy", "ZL-off": "Voynich, line-first letters off", "IT-off": "Voynich, second typed copy, line-first letters off"}.get(book, pathlib.Path(book).stem)
    cut = sum(len(l) for page in P[:len(P) * 4 // 5] for l in page)
    words = [tuple(w) for page in P for l in page for w in l]
    L = Ls[2]
    if two:
        key = key if book.startswith("two:") else None  # a key for whole words says nothing about parts
        assert key is None or len(key) == 2 * len(words), (book, len(key or []), len(words))
        learn, test = max((two_letters(words, cut, Ls, L1, len(names), s, tries=tries) for s in range(starts)), key=lambda q: reads(q[0], L, L1)[0])
        ids, cut, words = {w for w in words[:cut]}, 2 * cut, [None] * (2 * len(words))
    else:
        assert key is None or len(key) == len(words), (book, len(key or []), len(words))
        ids = {}
        w = np.array([ids.setdefault(v, len(ids)) for v in words[:cut]])
        best = max((solve(w, len(ids), Ls, len(names), s, 2.0 ** L1) for s in range(starts)), key=lambda q: q[1])
        a = best[0]
        learn = a[w]
        test = np.array([a[ids[v]] if v in ids else -1 for v in words[cut:]])
    row = [name, "two letters to a word" if two else "a letter to a word", {"A": "first way", "B": "second way", "AB": "both ways"}[way], cut, len(words) - cut, len(ids), f"{reads(learn, L, L1)[0]:.3f}", f"{reads(test, L, L1)[0]:.3f}", reads(test, L, L1)[1]]
    if key:
        ix = {c: i for i, c in enumerate(names)}
        k = np.array([ix.get(c, -2) for c in key])
        seen = test >= 0
        row += [f"{(learn == k[:cut]).mean():.3f}", f"{(test[seen] == k[cut:][seen]).mean():.3f}" if seen.any() else "", f"{seen.mean():.3f}"]
        show = "".join(names[i] if i >= 0 else "_" for i in test[:150])
        row += [show, "".join(key[cut:cut + 150])]
    else:
        row += ["", "", f"{(test >= 0).mean():.3f}", "".join(names[i] if i >= 0 else "_" for i in test[:150]), ""]
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(a[2:].split("=") for a in sys.argv[1:] if a.startswith("--"))
    names, Ls, L1 = language(args[0], args[1])
    head = ("read as", "book", "rule tried", "pages", "pieces learned on", "pieces kept back", "different pieces", "reads, learning pages", "reads, pages kept back", "places scored", "letters right, learning", "letters right, kept back", "kept-back pieces seen before", "first 150 letters read on the pages kept back", "what they really say")
    out = pathlib.Path(opt["out"]) if "out" in opt else None
    if out and not out.exists():
        out.write_text("# written by tools/read-hidden.py\n" + "\t".join(head) + "\n", encoding="utf-8", newline="\n")
    print(*head, sep="\t")
    for book in args[2:]:
        row = [args[1]] + [str(x) for x in one(book, opt.get("way", "B"), names, Ls, L1, int(opt.get("starts", 2)), opt.get("parts") == "2", args[0], int(opt.get("tries", 6)))]
        print(*row, sep="\t", flush=True)
        if out:
            with open(out, "a", encoding="utf-8", newline="\n") as f:
                f.write("\t".join(row) + "\n")


if __name__ == "__main__":
    main()
