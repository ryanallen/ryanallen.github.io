"""Are long words broken in two near the right edge to fill the line? JJJRLandau's prediction (mailing list, 28 August 2002).

    python voynich/tools/line-fill.py

On the working pages, lines of five words or more. For each place in the line, counted from the end (the last two words, the two before
them, and so on to the first two): how often the two words side by side, written as one, make a word found at least three times elsewhere in
the book; and the mean length of a word in signs at each place from the end. If the writers split long words to stretch a line to the margin,
the pairs at the end join into known words more often than pairs in the middle, and words there are shorter. For the Voynich in two typed
copies, quimqu's five fakes and our five, and for old German manuscripts typed line for line as the scribe wrote them (the Reference
Corpus of Middle High German, sources/corpora/rem: prose and verse apart, each book counted by itself and the counts added up), to see
what the same count gives where we know the words. Writes meaning/line-fill.tsv.
"""
import collections, html, importlib, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
SC = importlib.import_module("parts-sort-scribes")
T = SC.T


PLACES = ("the first two words", "in between", "the two before them", "the last two words")


def count(L, n):
    """Add one book's lines to the tally n: pairs at each place, pairs that join into a word found three times or more, lengths."""
    C = collections.Counter(w for l in L for w in l)
    for l in L:
        for i in range(len(l) - 1):
            place = PLACES[3] if i == len(l) - 2 else PLACES[2] if i == len(l) - 3 else PLACES[0] if i == 0 else PLACES[1]
            q = n[place]
            q[0] += 1
            q[1] += C[l[i] + l[i + 1]] >= 3
            q[2] += len(l[i + 1])


def german():
    """Old German manuscripts line for line: {"prose": [lines of each book], "verse": [...]}, lines of five words or more, a word as a tuple of letters."""
    out = {"prose": [], "verse": []}
    for f in sorted((grid.ROOT / "sources/corpora/rem").glob("*.xml")):
        t = f.read_text(encoding="utf-8")
        g = re.search(r"<genre>([A-Z]+)", t)
        if not g or g.group(1) not in ("P", "V"):
            continue
        at, D = {}, []
        for m in re.finditer(r'<tok_dipl id="(\w+)"[^>]*utf="([^"]*)"', t):
            at[m.group(1)] = len(D)
            D.append(tuple(re.sub(r"[^a-zäöüßſ]", "", html.unescape(m.group(2)).lower())))
        L = []
        for a in re.findall(r'<line [^>]*range="([^"]+)"', t):
            a = a.split("..")
            if a[0] in at and a[-1] in at:
                l = [w for w in D[at[a[0]]:at[a[-1]] + 1] if w]
                if len(l) >= 5:
                    L.append(l)
        if len(L) >= 200:
            out["prose" if g.group(1) == "P" else "verse"].append(L)
    return out


def self_test():
    n = collections.defaultdict(lambda: [0, 0, 0])
    L = [[tuple("ab"), tuple("cd"), tuple("e"), tuple("f"), tuple("gh"), tuple("ij")]] * 3 + [[tuple("ghij"), tuple("x"), tuple("y"), tuple("z"), tuple("q")]] * 3
    count(L, n)
    ok = n[PLACES[3]][1] == 3 and n[PLACES[0]][1] == 0 and n[PLACES[3]][0] == 6
    print("self-test", "pass" if ok else "FAIL", dict(n))
    return ok


def main():
    if "--self-test" in sys.argv:
        sys.exit(0 if self_test() else 1)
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
            n = collections.defaultdict(lambda: [0, 0, 0])
            count(L, n)
            for place in PLACES:
                q = n[place]
                rows.append((name, said, place, str(q[0]), f"{100 * q[1] / q[0]:.2f}", f"{q[2] / q[0]:.2f}"))
                if "Voynich" in name or name.endswith(" 1"):
                    print(*rows[-1], sep="\t")
    for kind, booksL in german().items():
        n = collections.defaultdict(lambda: [0, 0, 0])
        for L in booksL:
            count(L, n)
        for place in PLACES:
            q = n[place]
            rows.append((f"Old German {kind}, {len(booksL)} manuscripts", "as the scribe wrote the lines", place, str(q[0]), f"{100 * q[1] / q[0]:.2f}", f"{q[2] / q[0]:.2f}"))
            print(*rows[-1], sep="\t")
    (grid.ROOT / "meaning/line-fill.tsv").write_text("# written by tools/line-fill.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
