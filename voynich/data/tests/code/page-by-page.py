"""Are some pages real and some filler? The link between neighbouring words, page by page.

    python -X utf8 voynich/tools/page-by-page.py          writes meaning/page-by-page.tsv and meaning/page-by-page-pages.tsv
    python -X utf8 voynich/tools/page-by-page.py --self-test

The owner, 24 December 2026: "maybe some of our pages are real and some are filler / fake." Every test before this scored the book whole or by
its two ways of writing. The strongest thing the book has that jumbled text has not is the link between the end of one word and the start of the
next inside a line. If some pages were filler written without it, those pages would show no link. So for every working page with 60 pairs of
neighbours or more: the link between the last sign of a word and the first sign of the next (bits a pair, counted plainly), beside the same after
the second words are dealt out again among the page's pairs 200 times; the page's score is how many spreads of the dealt-out value the real one
stands above it. A page with a score under 2 shows no link that luck would not give. Counted for the Voynich in two typed copies, our five fakes
and quimqu's five (which have the link on every page by the way they are made), German hidden one letter to a word (a real message on every
page), and the Voynich with the words of each page mixed (no link anywhere, so it shows how many pages pass 2 by luck). A book that is part filler has more pages under 2 than a whole book of the same page sizes.
The second table lists every Voynich page with its score, its way of writing, its scribe and what is drawn on it.
"""
import collections, csv, importlib, math, pathlib, random, statistics, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
SC = importlib.import_module("parts-sort-scribes")
T = SC.T
ROOT = grid.ROOT


def mi(P):
    n = len(P)
    a, b, ab = collections.Counter(x for x, _ in P), collections.Counter(y for _, y in P), collections.Counter(P)
    return sum(c / n * math.log2(c * n / (a[x] * b[y])) for (x, y), c in ab.items())


def score(P, r, times=200):
    """How many spreads the page's link stands above the same pairs with the second words dealt out again."""
    real = mi(P)
    ys = [y for _, y in P]
    sims = []
    for _ in range(times):
        r.shuffle(ys)
        sims.append(mi(list(zip((x for x, _ in P), ys))))
    return (real - statistics.mean(sims)) / (statistics.pstdev(sims) or 1e-9), real - statistics.mean(sims)


def pages(g, keep=None):
    for p, lines in g.items():
        if keep is not None and p not in keep:
            continue
        P = [(l[i][-1], l[i + 1][0]) for l in lines for i in range(len(l) - 1) if l[i] and l[i + 1]]
        if len(P) >= 60:
            yield p, P


def self_test():
    r = random.Random(1)
    linked = [(x, x) if r.random() < 0.5 else (x, r.choice("abcdef")) for x in (r.choice("abcdef") for _ in range(150))]
    loose = [(r.choice("abcdef"), r.choice("abcdef")) for _ in range(150)]
    a, b = score(linked, r)[0], score(loose, r)[0]
    ok = a > 5 and abs(b) < 3
    print("self-test", "pass" if ok else "FAIL", round(a, 1), round(b, 1))
    return ok


def main():
    if "--self-test" in sys.argv:
        sys.exit(0 if self_test() else 1)
    sys.stdout.reconfigure(encoding="utf-8")
    r = random.Random(81)
    info = {q["page"]: q for q in csv.DictReader((ROOT / "pages/text-pages.tsv").open(encoding="utf-8"), delimiter="\t")}
    books = {"Voynich": SC.voynich("ZL"), "Voynich, second typed copy": SC.voynich("IT")}
    for f in sorted((ROOT / "sources/controls/hidden/hid2").glob("my fake ?.txt")):
        books[f.stem] = SC.named(f)
    for f in sorted((ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        books["quimqu's fake " + f.stem[-1]] = SC.named(f)
    f = ROOT / "sources/controls/hidden/hid2/German letter.txt"
    if f.exists():
        books["German hidden one letter to a word"] = SC.named(f)
    mixed = collections.OrderedDict()
    for p, lines in books["Voynich"].items():
        ws = [w for l in lines for w in l]
        r.shuffle(ws)
        it = iter(ws)
        mixed[p] = [[next(it) for _ in l] for l in lines]
    books["Voynich, the words of each page mixed"] = mixed
    rows = [("book", "pages", "pages with 60 pairs or more", "middle score", "pages scoring under 2", "share under 2 (%)", "pages scoring under 0", "lowest score",
             "pages with 200 pairs or more", "of those, scoring under 2")]
    listing = [("typed copy", "page", "way of writing", "scribe", "what is drawn", "pairs", "link over dealt-out (bits)", "score")]
    for name, g in books.items():
        for way, said in (("B", "second way"), ("A", "first way")):
            S, big = [], []
            for p, P in pages(g, T.DEV):
                if T.CUR.get(p) != way:
                    continue
                z, over = score(P, r)
                S.append(z)
                if len(P) >= 200:
                    big.append(z)
                if name.startswith("Voynich"):
                    q = info.get(p, {})
                    listing.append((name, p, said, q.get("hand", ""), q.get("illustration", ""), str(len(P)), f"{over:.3f}", f"{z:.1f}"))
            if S:
                rows.append((name, said, str(len(S)), f"{statistics.median(S):.1f}", str(sum(z < 2 for z in S)), f"{100 * sum(z < 2 for z in S) / len(S):.0f}",
                             str(sum(z < 0 for z in S)), f"{min(S):.1f}", str(len(big)), str(sum(z < 2 for z in big))))
                print(*rows[-1], sep="\t")
    for f, R in (("page-by-page.tsv", rows), ("page-by-page-pages.tsv", listing)):
        (ROOT / "meaning" / f).write_text("# written by tools/page-by-page.py\n" + "\n".join("\t".join(q) for q in R) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
