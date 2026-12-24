"""Once the end of a word is known, does the rest of that word say anything about how the next word starts?

    python voynich/tools/habit-or-message.py FOLDER [NAME=DIR ...]     FOLDER as in texts_all.py; DIR: more fakes in the skribe's layout

A habit of fitting each word to the end of the word before stops at that end. A message hidden two letters to a word does not: the start of a
word is a letter, its end the next letter and the start of the next word the one after, and in a language a letter depends on the letter two
back as well. So for each pair of neighbors in a line: how much the start of the first word (its first two signs), or the whole first word, tells
about the first sign or the first two signs of the second, once the last two or the last three signs of the first are known, in bits a pair.
Counted plainly this is too high on a small text, so the same is counted after the first words are dealt out again among the pairs of their page
whose first word has the same last signs and stands in the same part of its line (20 times over), which keeps what the end tells, what the
page likes and what the ends of a line do, and breaks the rest; the number
given is the first less the second. Then the same for first sign against first sign, split into the part that comes from pairs starting with the same
sign and the part from pairs that start differently: a writer who likes to begin a word as the last one began gives only the first part, and
a message gives both. Last, the pair of first signs that adds the most to it, and what is left without that pair: a rule about one pair of
signs sits in one place, and a language or a message is spread over many. For the Voynich in two typed copies, quimqu's five fakes, our five plain fakes, our five taught to fit the last two signs,
German and Latin hidden two letters to a word with 20 and 40 choices, as written and jumbled, and the German, Latin and Italian Bibles as they
are written. Writes meaning/habit-or-message.tsv.
"""
import collections, concurrent.futures as cf, importlib, math, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
PS, SC = importlib.import_module("parts-sort"), importlib.import_module("parts-sort-scribes")
T = SC.T
FROM = {"its first two signs": lambda w: w[:2], "the whole word": lambda w: w}
FROM2 = {"first sign": lambda w: w[:1]}
TO = {"first sign": lambda w: w[:1], "first two signs": lambda w: w[:2]}


def pairs(P):
    return [((p, i == 0, i == len(l) - 2), l[i], l[i + 1]) for p, page in enumerate(P) for l in page for i in range(len(l) - 1)]


def traded(X, k, seed):
    """The first words dealt out again among the pairs of their page whose first word has the same last k signs and stands in the same part
    of its line (first, the one before the last, or between)."""
    r, same = random.Random(seed), collections.defaultdict(list)
    for i, (p, a, b) in enumerate(X):
        same[p, tuple(a[-k:])].append(i)
    X = list(X)
    for spots in same.values():
        ws = [X[i][1] for i in spots]
        r.shuffle(ws)
        for i, w in zip(spots, ws):
            X[i] = (X[i][0], w, X[i][2])
    return X


def told(X, k, frm, to, same=None):
    """I(to(next word); frm(word) | last k signs of word), in bits a pair, counted plainly. same: only the part from pairs where the two
    pieces are the same (True) or differ (False)."""
    n = collections.Counter((tuple(a[-k:]), tuple(frm(a)), tuple(to(b))) for _, a, b in X)
    N = sum(n.values())
    x, xy, xz = collections.Counter(), collections.Counter(), collections.Counter()
    for (s, t, f), c in n.items():
        x[s] += c
        xy[s, t] += c
        xz[s, f] += c
    return sum(c / N * math.log2(c * x[s] / xy[s, t] / xz[s, f]) for (s, t, f), c in n.items() if same is None or (t == f) == same)


def cells(X):
    """The same first sign against first sign with the last two signs known, as what each pair of first signs adds to it."""
    n = collections.Counter((tuple(a[-2:]), tuple(a[:1]), tuple(b[:1])) for _, a, b in X)
    N = sum(n.values())
    x, xy, xz, out = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for (s, t, f), c in n.items():
        x[s] += c
        xy[s, t] += c
        xz[s, f] += c
    for (s, t, f), c in n.items():
        out[t[0], f[0]] += c / N * math.log2(c * x[s] / xy[s, t] / xz[s, f])
    return out


def one(job):
    pages, name, P = job
    P = PS.Q.tuned(PS.Q.kit(P[0]), *P[1:], True) if isinstance(P, tuple) else P  # a hidden book is written here, in the worker
    X = pairs(P)
    row = [pages, name, str(len(X))]
    for k in (2, 3):
        Qs = [traded(X, k, s) for s in range(20)]
        for frm in FROM.values():
            for to in TO.values():
                row.append(f"{told(X, k, frm, to) - sum(told(Q, k, frm, to) for Q in Qs) / len(Qs):.4f}")
    first, Qs = FROM2["first sign"], [traded(X, 2, s) for s in range(20)]  # is it only the same start written again?
    for same in (None, True, False):
        row.append(f"{told(X, 2, first, first, same) - sum(told(Q, 2, first, first, same) for Q in Qs) / len(Qs):.4f}")
    again = lambda Y: sum(a[:1] == b[:1] for _, a, b in Y) / len(Y)
    row += [f"{again(X):.4f}", f"{sum(again(Q) for Q in Qs) / len(Qs):.4f}"]
    A, B = cells(X), collections.Counter()  # which pair of first signs carries the most, and how much of the whole
    for Q in Qs:
        for k, v in cells(Q).items():
            B[k] += v / len(Qs)
    d = sorted(((A[k] - B[k], k) for k in set(A) | set(B)), reverse=True)
    whole = sum(v for v, _ in d)
    eva = {v: k for k, v in PS.F.CUR.items()} if pages != "a real language as written" else {}
    row += [" then ".join(eva.get(c, c) for c in d[0][1]), f"{d[0][0]:.4f}", f"{whole - d[0][0]:.4f}"]
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    books = {"Voynich": SC.voynich("ZL"), "Voynich, second typed copy": SC.voynich("IT")}
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        books["quimqu's fake " + f.stem[-1]] = SC.named(f)
    for f in sorted((grid.ROOT / "sources/controls/hidden/hid2").glob("my fake ?.txt")):
        books[f.stem] = SC.named(f)
    for f in sorted((grid.ROOT / "sources/controls/hidden/back-full").glob("full ?.txt")):
        books[f"my fake {f.stem[-1]}, taught the last two signs"] = SC.named(f)
    for a in sys.argv[2:]:  # more fakes: NAME=FOLDER
        name, d = a.split("=")
        for f in sorted(pathlib.Path(d).glob("* ?.txt")):
            books[f"my fake {f.stem[-1]}, {name}"] = SC.named(f)
    sets = {"second way": lambda p: T.CUR[p] == "B", "first way": lambda p: T.CUR[p] == "A"}
    jobs = [(s, n, [g[p] for p in g if p in T.DEV and keep(p)]) for s, keep in sets.items() for n, g in books.items()]
    T.cut.__defaults__ = (60000,)
    B = T.bible(sys.argv[1])
    for lang in ("German", "Latin"):
        s = [c for page in B["Bible, " + lang] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][:18000]
        for way, said in (("B", "second way"), ("A", "first way")):
            V = [g for p, g in books["Voynich"].items() if p in T.DEV and T.CUR[p] == way]
            for n in (20, 40):
                for jumbled in (False, True):
                    t = s[:]
                    if jumbled:
                        random.Random(5).shuffle(t)
                    jobs.append((f"a hidden book copying the {said}", f"{lang}, {n} choices" + (", jumbled" if jumbled else ""), (V, [t[i:i + 2] for i in range(0, len(t), 2)], n, 1)))
    for lang in ("German", "Latin", "Italian"):  # the language itself, a letter a sign, about as many words as the pages written the second way
        P, n = [], 0
        for page in B["Bible, " + lang]:
            if n < 16000:
                P.append(page)
                n += sum(len(l) for l in page)
        jobs.append(("a real language as written", lang + " Bible", P))
    rows = [("pages", "text", "pairs", *(f"{f} about the next word's {t}, last {k} signs known" for k in ("two", "three") for f in FROM for t in TO),
             "its first sign about the next word's first sign, last two signs known", "of that, from pairs that start the same", "of that, from pairs that start differently",
             "share of pairs that start with the same sign", "the same share after dealing out",
             "the pair of first signs that adds the most", "what that pair adds", "what is left without it")]
    with cf.ProcessPoolExecutor(8) as ex:
        for q in ex.map(one, jobs):
            rows.append(tuple(q))
            print(*q, sep="\t", flush=True)
    (grid.ROOT / "meaning/habit-or-message.tsv").write_text("# written by tools/habit-or-message.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
