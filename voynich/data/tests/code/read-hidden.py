"""Work out rules that turn a book's words into letters, and see if they read on pages the rules never saw.

    python voynich/tools/read-hidden.py FOLDER LANGUAGE BOOK [BOOK ...] [--way=B] [--starts=2] [--parts=2] [--out=TABLE.tsv]     FOLDER as in texts_all.py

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
letters to a word: every word is cut into a start and an end, by how common the pieces are on the learning pages, and each piece gets a letter.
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
    s = [c for page in T.bible(folder)["Bible, " + lang] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][60000:]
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


def pages(book, way):
    g = SC.voynich(book) if book in ("ZL", "IT") else SC.named(pathlib.Path(book))
    return [(p, g[p]) for p in g if p in T.DEV and T.CUR[p] == way]


def key_of(book, way):
    """The hidden letter behind each word of the working pages written this way, if the book has a key."""
    f = pathlib.Path(book)
    if book in ("ZL", "IT") or not (f.parent / "keys.json").exists():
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


def solve(w, V, Ls, K, seed, share, steps=(40, 100, 250, 600, 1500, 10 ** 9), hold=1.0):
    """A letter for each of V words, so the stream w reads as well as it can. The commonest words are worked out first with the rest left
    blank, then more are let in, step by step. Returns the letters and the score in bits a letter."""
    r = np.random.default_rng(seed)
    where = [np.flatnonzero(w == v) for v in range(V)]
    order = sorted(range(V), key=lambda v: -len(where[v]))
    a = np.full(V, K)
    x = a[w]
    off = np.arange(N)
    have = np.zeros(K + 1)  # words of the stream that read as each letter so far
    have[K] = len(w)

    def best(v, L, temp):
        P = where[v]
        S = np.unique(np.clip((P[:, None] - off[None]).ravel(), 0, len(x) - N))
        W = x[S[:, None] + off[None]]
        M = w[S[:, None] + off[None]] == v
        Wc = np.where(M[None], np.arange(K)[:, None, None], W[None])
        sc = L[Wc[..., 0], Wc[..., 1], Wc[..., 2], Wc[..., 3]].sum(1)
        have[a[v]] -= len(P)
        known = len(w) - have[K]  # a letter already used more than the language uses it costs, one used less is helped
        sc = sc - hold * len(P) * np.log2((have[:K] + len(P) + 1) / ((known + len(P) + K) * share))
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
        n = min(n, V)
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
        if n == V:
            break
    L = Ls[2]
    return a, float(L[x[:-3], x[1:-2], x[2:-1], x[3:]].mean())


def reads(x, L, L1):
    """Bits a letter that the three letters before help, over places where all four are known (-1 is a blank)."""
    ok = (x[:-3] >= 0) & (x[1:-2] >= 0) & (x[2:-1] >= 0) & (x[3:] >= 0)
    if not ok.any():
        return 0.0, 0
    a, b, c, d = x[:-3][ok], x[1:-2][ok], x[2:-1][ok], x[3:][ok]
    return float((L[a, b, c, d] - L1[d]).mean()), int(ok.sum())


def parts(P, cutoff):
    """Every word cut into a start and an end, as part-codes.py cuts them, counted on the learning pages only. A word of one sign is a start."""
    words = [w for page in P for l in page for w in l]
    A, B = PC.cut(collections.Counter(tuple(w) for w in words[:cutoff] if len(w) > 1))
    out = []
    for w in words:
        w = tuple(w)
        if len(w) < 2:
            out.append(("start", w))
            continue
        i = max(range(1, len(w)), key=lambda i: (A[w[:i]] * B[w[i:]], A[w[:i]] + B[w[i:]]))
        out += [("start", w[:i]), ("end", w[i:])]
    return out, sum(1 if len(w) < 2 else 2 for w in words[:cutoff])


def hidden(folder, lang, n, way):
    """A book that hides LANGUAGE two letters to a word, with n starts and n ends for each letter, copying the Voynich pages written this way."""
    T.cut.__defaults__ = (400000,)
    s = [c for page in T.bible(folder)["Bible, " + lang] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][:18000]
    V = [g for _, g in pages("ZL", way)]
    return PC.tuned(PC.kit(V), [s[i:i + 2] for i in range(0, len(s), 2)], n, 1, True), s


def one(book, way, names, Ls, L1, starts, two, folder):
    if book.startswith("two:"):  # two:LANGUAGE:CHOICES[:jumbled]
        _, lang, n, *j = book.split(":")
        P, key = hidden(folder, lang, int(n), way)
        if j:
            key = key[:]
            random.Random(5).shuffle(key)
            P, key = PC.tuned(PC.kit([g for _, g in pages("ZL", way)]), [key[i:i + 2] for i in range(0, len(key), 2)], int(n), 1, True), key
        name = f"{lang} hidden two letters to a word, {n} choices" + (", jumbled" if j else "")
    else:
        P, key, name = [g for _, g in pages(book, way)], key_of(book, way), {"ZL": "Voynich", "IT": "Voynich, second typed copy"}.get(book, pathlib.Path(book).stem)
    cut = sum(len(l) for page in P[:len(P) * 4 // 5] for l in page)
    if two:
        words, cut = parts(P, cut)
        key = key if book.startswith("two:") else None  # a key for whole words says nothing about parts
    else:
        words = [tuple(w) for page in P for l in page for w in l]
    assert key is None or len(key) == len(words), (book, len(key or []), len(words))
    ids = {}
    w = np.array([ids.setdefault(v, len(ids)) for v in words[:cut]])
    best = max((solve(w, len(ids), Ls, len(names), s, 2.0 ** L1) for s in range(starts)), key=lambda q: q[1])
    L = Ls[2]
    a = best[0]
    learn = a[w]
    test = np.array([a[ids[v]] if v in ids else -1 for v in words[cut:]])
    row = [name, "two letters to a word" if two else "a letter to a word", {"A": "first way", "B": "second way"}[way], cut, len(words) - cut, len(ids), f"{reads(learn, L, L1)[0]:.3f}", f"{reads(test, L, L1)[0]:.3f}", reads(test, L, L1)[1]]
    if key:
        ix = {c: i for i, c in enumerate(names)}
        k = np.array([ix.get(c, -2) for c in key])
        seen = test >= 0
        row += [f"{(learn == k[:cut]).mean():.3f}", f"{(test[seen] == k[cut:][seen]).mean():.3f}", f"{seen.mean():.3f}"]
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
        row = [args[1]] + [str(x) for x in one(book, opt.get("way", "B"), names, Ls, L1, int(opt.get("starts", 2)), opt.get("parts") == "2", args[0])]
        print(*row, sep="\t", flush=True)
        if out:
            with open(out, "a", encoding="utf-8", newline="\n") as f:
                f.write("\t".join(row) + "\n")


if __name__ == "__main__":
    main()
