"""How much does the order of the words matter, and is the text read left to right, line by line?

    python voynich/tools/word-order.py FOLDER BOOKS          FOLDER as in texts_all.py; BOOKS: a folder of coded books and fakes (piece-codes.py)

Order. Montemurro and Zanette (2011) found that putting the words of a book in random order costs about the same in every language, some 3.5 bits a
word. Karl Kluge asked on the mailing list that May what the Voynich gives. Bits a letter are estimated from how long a stretch of text, starting
at each letter, has already been seen (Kontoyiannis and others 1998), and turned into bits a word. order: mixed up over the whole book less as
written. page: mixed up only inside each page less as written, so page subjects don't count. The first 120,000 letters and spaces of every text that
long, and the first 40,000 of every text, so older and shorter books can stand beside it: a longer stretch shows more order, so only rows of one
length compare. Writes meaning/word-order.tsv.

Paths. Berj Ensanian asked in June 2009 for other reading paths. In the Voynich the last letter of a word goes with the first letter of the word
read next. If the text ran another way, that link would be stronger along the true path. Each path gives pairs of words; the link is in bits, less
the same with the second words mixed up (tools/joins.py), on the same number of pairs for all. German poems and prose with their real lines, for
comparison. Writes meaning/reading-paths.tsv.
"""
import concurrent.futures as cf, importlib, math, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT, SIZES, MIXES = T.grid.ROOT, (120000, 40000), 2
J, LC = importlib.import_module("joins"), importlib.import_module("line-code")


def bits(s):
    """Bits a letter: n log2(n) over the summed lengths of the shortest stretches not seen before."""
    n, k, total = len(s), 0, 0.0
    H = 0
    for i in range(1, n):
        k = max(k - 1, 0)
        while i + k < n and s.find(s[i:i + k + 1], 0, i + k) >= 0:
            k += 1
        H += (k + 1) / math.log2(i + 1)
    return (n - 1) / H


def order(job):
    name, kind, P, SIZE = job
    pages, n = [], 0
    for p in P:
        w = [x for l in p for x in l]
        pages.append(w)
        n += sum(map(len, w)) + len(w)
        if n >= SIZE:
            break
    r, words = random.Random(4), [w for p in pages for w in p]
    per = min(n, SIZE) / len(words) if n <= SIZE else n / len(words)
    say = lambda ws: " ".join(ws)[:SIZE]
    real, book, page = bits(say(words)), [], []
    for _ in range(MIXES):
        a = words[:]
        r.shuffle(a)
        book.append(bits(say(a)))
        page.append(bits(say([w for p in pages for w in r.sample(p, len(p))])))
    return name, kind, min(n, SIZE), real * per, (st.mean(book) - real) * per, (st.mean(page) - real) * per


def paths(P):
    """{path: [(word, the word read next)]}"""
    out = {k: [] for k in ("left to right, inside a line", "right to left, inside a line", "end of a line to the start of the next", "end of a line to the end of the next (back and forth)",
                           "start of a line to the start of the next", "down, to the word below", "up, to the word above", "every other word", "end of a line to the start two lines down", "end of a line to the start of the line above")}
    K = list(out)
    for p in P:
        for i, l in enumerate(p):
            out[K[0]] += zip(l, l[1:])
            out[K[1]] += zip(l[1:], l)
            out[K[7]] += zip(l, l[2:])
            if i + 1 < len(p):
                q = p[i + 1]
                out[K[2]].append((l[-1], q[0]))
                out[K[3]].append((l[-1], q[-1]))
                out[K[4]].append((l[0], q[0]))
                out[K[5]] += zip(l[1:-1], q[1:-1])
                out[K[6]] += zip(q[1:-1], l[1:-1])
                out[K[9]].append((q[-1], l[0]))
            if i + 2 < len(p):
                out[K[8]].append((l[-1], p[i + 2][0]))
    return out


def link(job):
    name, P = job
    out, r = paths(P), random.Random(2)
    n = min(1500, min(map(len, out.values())))
    return name, n, {k: st.mean(J.tie([(a[-1], b[0]) for a, b in r.sample(v, n)], r) for _ in range(6)) for k, v in out.items()}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder, books = sys.argv[1], pathlib.Path(sys.argv[2])
    voy = {t: T.pages(T.copy(c)) for c, t in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy"))}
    V = {t: [[[LC.voynich(w) for w in l] for l in p] for p in P] for t, P in voy.items()}
    rem = T.rem(folder)
    jobs = [(t, P) for t, P in V.items()] + [(("German poem, " if n[0] == "V" else "German, not a poem, ") + n[2:], P) for n, P in rem.items()]
    with cf.ProcessPoolExecutor(6) as ex:
        R = list(ex.map(link, jobs))
        K = list(R[0][2])
        with open(ROOT / "meaning/reading-paths.tsv", "w", encoding="utf-8", newline="\n") as f:
            f.write("# written by tools/word-order.py\ntext\tpairs\t" + "\t".join(K) + "\n")
            for n, k, d in R:
                f.write(f"{n}\t{k}\t" + "\t".join(f"{d[x]:.3f}" for x in K) + "\n")
        G = [d for n, _, d in R if n.startswith("German")]
        for k in K:
            print(k.ljust(56), *(f"{d[k]:.3f}" for _, _, d in R[:2]), "| German middle", f"{st.median(d[k] for d in G):.3f}", flush=True)
        read = lambda f: list(importlib.import_module("hidden-letters").book(f, T.DEV)[0])
        jobs = [(t, "Voynich", P) for t, P in voy.items()]
        for f in sorted((ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
            jobs.append((f"quimqu's fake {f.stem[-1]}", "fake", read(f)))
        for f in sorted(books.glob("*.txt")):
            jobs.append((f.stem, "fake" if "fake" in f.stem else "in a code", read(f)))
        jobs += [(n, "real language", P) for n, P in T.bible(folder).items()]
        jobs += [("German, " + n[2:], "German manuscript", P) for n, P in rem.items()]
        for w, say in (("A", "first way"), ("B", "second way")):
            jobs += [(f"{t}, {say}", "Voynich", T.pages([l for l in T.copy(c) if T.CUR[l["page"]] == w])) for c, t in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy"))]
        jobs += [(n, {"language": "old book", "method": "fake or code"}[k], P) for n, (k, P) in importlib.import_module("meaning").texts().items() if k in ("language", "method")]
        long = lambda P: sum(len(w) + 1 for p in P for l in p for w in l)
        O = sorted(ex.map(order, [(*j, s) for s in SIZES for j in jobs if long(j[2]) >= s]), key=lambda t: (-t[2], t[4]))
    with open(ROOT / "meaning/word-order.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/word-order.py\ntext\tkind\tletters\tbits_a_word\torder\tpage\n")
        for n, k, s, b, o, p in O:
            f.write(f"{n}\t{k}\t{s}\t{b:.2f}\t{o:.3f}\t{p:.3f}\n")
            if k != "real language":
                print(n, k, s, f"{b:.2f} {o:.3f} {p:.3f}")
    for s in SIZES:
        L = [t for t in O if t[1] in ("real language", "German manuscript", "old book") and t[2] == s]
        print(s, len(L), "languages, order: lowest", [(t[0], round(t[4], 2), round(t[5], 2)) for t in L[:4]], "middle", round(st.median(t[4] for t in L), 2), "highest", round(L[-1][4], 2), "| page: lowest", round(min(t[5] for t in L), 2), "middle", round(st.median(t[5] for t in L), 2))


if __name__ == "__main__":
    main()
