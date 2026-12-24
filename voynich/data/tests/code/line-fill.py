"""Are long words broken in two near the right edge to fill the line? JJJRLandau's prediction (mailing list, 28 August 2002).

    python voynich/tools/line-fill.py

On the working pages, lines of five words or more. For each place in the line, counted from the end (the last two words, the two before
them, and so on to the first two): how often the two words side by side, written as one, make a word found at least three times elsewhere in
the book; and the mean length of a word in signs at each place from the end. If the writers split long words to stretch a line to the margin,
the pairs at the end join into known words more often than pairs in the middle, and words there are shorter. For the Voynich in two typed
copies, quimqu's five fakes and our five. Writes meaning/line-fill.tsv.
"""
import collections, importlib, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
SC = importlib.import_module("parts-sort-scribes")
T = SC.T


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    books = {"Voynich": SC.voynich("ZL"), "Voynich, second typed copy": SC.voynich("IT")}
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        books["quimqu's fake " + f.stem[-1]] = SC.named(f)
    for f in sorted((grid.ROOT / "sources/controls/hidden/hid2").glob("my fake ?.txt")):
        books[f.stem] = SC.named(f)
    rows = [("book", "pages", "place", "pairs", "pairs that join into a known word (%)", "mean length of the second word, in signs")]
    for name, g in books.items():
        for way, said in (("B", "second way"), ("A", "first way")):
            L = [[tuple(w) for w in l] for p in g if p in T.DEV and T.CUR[p] == way for l in g[p] if len(l) >= 5]
            C = collections.Counter(w for l in L for w in l)
            n = collections.defaultdict(lambda: [0, 0, 0])
            for l in L:
                for i in range(len(l) - 1):
                    place = "the last two words" if i == len(l) - 2 else "the two before them" if i == len(l) - 3 else "the first two words" if i == 0 else "in between"
                    q = n[place]
                    q[0] += 1
                    q[1] += C[l[i] + l[i + 1]] >= 3
                    q[2] += len(l[i + 1])
            for place in ("the first two words", "in between", "the two before them", "the last two words"):
                q = n[place]
                rows.append((name, said, place, str(q[0]), f"{100 * q[1] / q[0]:.2f}", f"{q[2] / q[0]:.2f}"))
                if "Voynich" in name or name.endswith(" 1"):
                    print(*rows[-1], sep="\t")
    (grid.ROOT / "meaning/line-fill.tsv").write_text("# written by tools/line-fill.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
