
"""When two words stand side by side, are only the letters that touch linked, or the far ones too?

    python voynich/tools/far-letters.py FOLDER [TEXTS]          FOLDER as in texts_all.py; TEXTS: a folder of coded books from piece-codes.py

For each pair of neighbors in a line, what a letter of the first word tells about a letter of the second (mutual information in bits, less the
same with the second letters mixed inside the page): the touching letters (last, first), the far letters (first, last), the two first letters and
the two last ones. In a language words go together because of what they mean, so all four should show it. A rule about how letters meet should
show only in the touching ones. Words of one letter and pairs of the same word twice are left out, since one letter would stand on both sides. Up to 6,000 pairs a
text (drawn five times, the mean); luck is the highest of 20 mixes of the far letters. Voynich letters are the ones Currier used.
The same for Bibles in a code for whole words: every word becomes one Voynich word, the commonest for the commonest, or one of 3 or 10 picked at random
(a Voynich word goes to only one Bible word while they last).
quimqu found the same thing with another measure on 25 October 2026 (voynich.ninja thread 6219, post 39): 98% of what the last letter tells about the
next Voynich word is its first letter, against 9 to 25% in ten other texts. Writes meaning/far-letters.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
F = importlib.import_module("firth-parts")
MOST, LEAST = 6000, 1500


def one(job):
    kind, name, pages = job
    r = random.Random(1)
    P = [(p, a, b) for p, page in enumerate(pages) for l in page for a, b in zip(l, l[1:]) if len(a) > 1 and len(b) > 1 and a != b]
    n = min(MOST, len(P))
    if n < LEAST:
        return None
    S = [r.sample(P, n) for _ in range(5)]
    got = [np.mean([F.told([(p, a[i], b[j]) for p, a, b in s], r) for s in S]) for i, j in ((-1, 0), (0, -1), (0, 0), (-1, -1))]
    luck = []
    for k in range(20):
        by = collections.defaultdict(list)
        for p, a, b in S[k % 5]:
            by[p].append((a[0], b[-1]))
        M = []
        for p, v in by.items():
            q = [b for _, b in v]
            r.shuffle(q)
            M += [(p, a, b) for (a, _), b in zip(v, q)]
        luck.append(F.told(M, r))
    return kind, name, str(n), *(f"{x:.3f}" for x in got), f"{max(luck):.3f}", f"{100 * got[1] / got[0]:.0f}" if got[0] > .01 else ""


def swapped(pages, words, ways, r):
    """Each word of a book becomes one of WAYS Voynich words that stand for it. words: the Voynich words, commonest first."""
    ranked = [w for w, _ in collections.Counter(w for page in pages for l in page for w in l).most_common()]
    book = {w: [words[i] if (i := k * ways + j) < len(words) else r.choice(words) for j in range(ways)] for k, w in enumerate(ranked)}
    return [[[r.choice(book[w]) for w in l] for l in page] for page in pages]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T, jobs = importlib.import_module("texts_all"), []
    code = lambda P: [[[tuple(F.CUR.get(u, "*") for u in grid.currier_signs(w)) for w in l] for l in page] for page in P]
    for c, name in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        for way, said in (("A", "first way"), ("B", "second way")):
            jobs.append(("Voynich", f"{name}, {said}", code(T.pages([l for l in T.copy(c) if l["page"] in T.DEV and T.CUR[l["page"]] == way]))))
    H = importlib.import_module("hidden-letters")
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        jobs.append(("fake", f"fake {f.stem[-1]}", code(H.book(f, set(T.DEV))[0])))
    for f in sorted(pathlib.Path(sys.argv[2]).glob("*.txt")) if len(sys.argv) > 2 else []:
        jobs.append(("coded book", f.stem, code(H.book(f, set(T.DEV))[0])))
    V = [w for w, _ in collections.Counter(w for l in T.copy("ZL") if l["page"] in T.DEV for w in l["w"]).most_common()]
    B, r = T.bible(sys.argv[1]), random.Random(2)
    for k in ("Latin", "Italian", "German"):
        jobs += [("word code", f"{k}, {n} made-up word{chr(115) * (n > 1)} for each real one", code(swapped(B["Bible, " + k], V, n, r))) for n in (1, 3, 10)]
    for kind, D in (("Bible", T.bible(sys.argv[1])), ("language", T.ud(sys.argv[1])), ("old German book", T.rem(sys.argv[1]))):
        jobs += [(kind, k, v) for k, v in D.items()]
    with cf.ProcessPoolExecutor(6) as ex:
        rows = [q for q in ex.map(one, jobs) if q]
    (grid.ROOT / "meaning/far-letters.tsv").write_text("# written by tools/far-letters.py\n" + "\n".join("\t".join(q) for q in [("kind", "text", "pairs", "touching", "far", "firsts", "lasts", "luck", "far_share"), *rows]) + "\n", encoding="utf-8", newline="\n")
    for q in rows:
        if q[0] in ("Voynich", "fake", "coded book", "word code"):
            print(*q, sep="\t")
    for kind in ("Bible", "language", "old German book"):
        R = sorted((q for q in rows if q[0] == kind), key=lambda q: float(q[4]))
        s = sorted(float(q[8]) for q in R if q[8])
        print(kind, len(R), "far not above luck:", sum(float(q[4]) <= float(q[7]) for q in R), "far share lowest, middle, highest", s[0], s[len(s) // 2], s[-1])
        for q in R[:8]:
            print("  ", *q[1:], sep="\t")


if __name__ == "__main__":
    main()

