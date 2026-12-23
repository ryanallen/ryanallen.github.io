
"""Is each Voynich word two letters in code, as Robert Firth proposed on the mailing list on 6 February 1995 (Notes, Part 24)?

    python voynich/tools/firth-parts.py FOLDER          FOLDER as in texts_all.py

Firth listed 23 first parts and 21 second parts, each standing for a letter: a word is a first part and a second part, and "the spaces add no
information". Jim Reeds asked how much of the text the list covers. This counts it, and tests what the idea predicts. If the spaces mean nothing,
a letter tells as much about the next one inside a word as across a space. Told apart by mutual information in bits, less the same with the
second members mixed up within the page. Real languages, cut into pairs of letters the same way, are the control, and the fakes are the other one.
Only runs of words that all fit the list are used across a space. Writes meaning/firth-parts.tsv.
"""
import collections, importlib, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
# EVA to the letters Prescott Currier used, which Firth wrote in
CUR = {"a": "A", "o": "O", "d": "8", "y": "9", "q": "4", "s": "2", "ch": "S", "sh": "Z", "e": "C", "l": "E", "r": "R", "k": "F", "t": "P", "f": "V", "p": "B", "cth": "Q", "ckh": "X", "cph": "W",
       "cfh": "Y", "m": "J", "n": "D", "in": "N", "iin": "M", "iiin": "3", "i": "I"}
FIRST = "2 4O 4OF 4OP 8 9F 9P F O OF OP P Q S SF SP SQ SW SX W X Z ZO".split()
SECOND = "89 8AE 8AM AE AJ AM AN AR C9 CC9 COE OE OM OR S9 SC9 SO SOE SOR Z9 9".split()


def told(pairs, r):
    """pairs: [(page, a, b)]. Bits a tells about b, less the same with b mixed within the page."""
    def mi(P):
        n, ab, a, b = len(P), collections.Counter(P), collections.Counter(x for x, _ in P), collections.Counter(y for _, y in P)
        return sum(v / n * np.log2(v * n / a[x] / b[y]) for (x, y), v in ab.items())
    by = collections.defaultdict(list)
    for p, a, b in pairs:
        by[p].append((a, b))
    mixed = []
    for _ in range(20):
        M = []
        for v in by.values():
            q = [b for _, b in v]
            r.shuffle(q)
            M += zip([a for a, _ in v], q)
        mixed.append(mi(M))
    return mi([(a, b) for _, a, b in pairs]) - np.mean(mixed)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T, r = importlib.import_module("texts_all"), random.Random(1)
    split = lambda w: [(w[:i], w[i:]) for i in range(1, len(w)) if w[:i] in FIRST and w[i:] in SECOND]
    rows = []

    def add(name, pages, code):
        words = fits = two = 0
        inside, across = [], []
        for p, page in enumerate(pages):
            for l in page:
                last = None
                for w in l:
                    s = split(code(w))
                    words, fits, two = words + 1, fits + bool(s), two + (len(s) > 1)
                    if s:
                        inside.append((p, *s[0]))
                        if last:
                            across.append((p, last, s[0][0]))
                    last = s[0][1] if s else None
        rows.append((name, words, f"{fits / words:.3f}", f"{two / words:.3f}", len(across), f"{told(inside, r):.3f}", f"{told(across, r):.3f}"))
        print(*rows[-1], sep="\t", flush=True)
    code = lambda w: "".join(CUR.get(u, "*") for u in grid.currier_signs(w))
    for c, name in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        for way, said in (("A", "first way"), ("B", "second way")):
            add(f"{name}, {said}", T.pages([l for l in T.copy(c) if l["page"] in T.DEV and T.CUR[l["page"]] == way]), code)
    H = importlib.import_module("hidden-letters")
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        for way, said in (("A", "first way"), ("B", "second way")):
            add(f"fake {f.stem[-1]}, {said}", H.book(f, {p for p in T.DEV if T.CUR[p] == way})[0], code)
    T.cut.__defaults__ = (60000,)
    for name, pages in T.bible(sys.argv[1]).items():
        if name in ("Bible, Latin", "Bible, Italian", "Bible, German"):
            s, inside, across = [c for p in pages for l in p for w in l for c in re.sub(r"[\W\d_]", "", w.lower())][:16000], [], []
            for i in range(0, len(s) - 2, 2):
                inside.append((i // 200, s[i], s[i + 1]))
                across.append((i // 200, s[i + 1], s[i + 2]))
            rows.append((name + ", two letters to a word", len(inside), "", "", len(across), f"{told(inside, r):.3f}", f"{told(across, r):.3f}"))
            print(*rows[-1], sep="\t", flush=True)
    head = ("text", "words", "fit", "fit_two_ways", "joins", "inside", "across")
    (grid.ROOT / "meaning/firth-parts.tsv").write_text("# written by tools/firth-parts.py\n" + "\n".join("\t".join(map(str, q)) for q in [head, *rows]) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

