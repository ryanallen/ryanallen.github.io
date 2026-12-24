"""Where in the next word does the habit of looking two signs back show?

    python voynich/tools/two-back-where.py FOLDER [NAME=DIR ...]     FOLDER as in texts_all.py; DIR: more fakes in the skribe's layout

For each pair of neighbors in a line: how much the last two signs of the first word tell about a piece of the second, once its last sign is known,
in bits a pair. Counted plainly, this is too high on a small text, so the same is counted after words trade places on their page (parts-sort.py,
20 times over), which keeps every last sign beside every first sign and breaks the rest; the number given is the first less the second. Pieces of
the second word: its first sign, first two, three and four signs, whether an e stands right after its first tall letter, how many e it has, its
last two signs, and the whole word. For the Voynich in two typed copies, quimqu's five fakes and our five, on the pages written the second way
by scribe 2 and by scribe 3, and on the pages written the first way, and for German hidden two letters to a word with 20 and 40 choices, as written
and jumbled (part-codes.py): a message does this too, because the end of a word is a letter. Writes meaning/two-back-where.tsv.
"""
import collections, concurrent.futures as cf, csv, importlib, math, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
PS, SC = importlib.import_module("parts-sort"), importlib.import_module("parts-sort-scribes")
T = SC.T
TALL = set("FPBVQXWY")  # k t p f and the four with a bench, in Currier's signs


def e_after(w):
    i = next((i for i, c in enumerate(w) if c in TALL), None)
    return None if i is None else i + 1 < len(w) and w[i + 1] == "C"


PIECES = {"first sign": lambda w: w[:1], "first two signs": lambda w: w[:2], "first three signs": lambda w: w[:3], "first four signs": lambda w: w[:4],
          "an e after the tall letter": e_after, "how many e": lambda w: w.count("C"), "last two signs": lambda w: w[-2:], "the whole word": lambda w: w}


def told(P, piece, lines=False):
    """I(piece of the next word; last two signs | last sign), in bits a pair, counted plainly. lines: the last word of a line and the first of the next."""
    pairs = ((a[-1], b[0]) for page in P for a, b in zip(page, page[1:]) if a and b) if lines else ((a, b) for page in P for l in page for a, b in zip(l, l[1:]))
    n = collections.Counter((a[-1], a[-2:], piece(b)) for a, b in pairs)
    N = sum(n.values())
    x, xy, xz = collections.Counter(), collections.Counter(), collections.Counter()
    for (s, t, f), c in n.items():
        x[s] += c
        xy[s, t] += c
        xz[s, f] += c
    return sum(c / N * math.log2(c * x[s] / xy[s, t] / xz[s, f]) for (s, t, f), c in n.items())


def one(job):
    pages, name, P = job
    P = PS.Q.tuned(PS.Q.kit(P[0]), *P[1:], True) if isinstance(P, tuple) else P  # a hidden book is written here, in the worker
    row = [pages, name, str(sum(len(l) for page in P for l in page))]
    traded = [PS.traded(P, s) for s in range(20)]
    for piece in PIECES.values():
        row.append(f"{told(P, piece) - sum(told(Q, piece) for Q in traded) / len(traded):.4f}")
    for piece in (PIECES["first sign"], PIECES["first two signs"]):  # over the end of a line, where a message runs on and a habit of the pen may not
        row.append(f"{told(P, piece, True) - sum(told(Q, piece, True) for Q in traded) / len(traded):.4f}")
    row.append(str(sum(len(page) - 1 for page in P if page)))
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    hand = {q["page"]: q["hand"] for q in csv.DictReader(open(grid.ROOT / "pages/text-pages.tsv", encoding="utf-8"), delimiter="\t")}
    books = {"Voynich": SC.voynich("ZL"), "Voynich, second typed copy": SC.voynich("IT")}
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        books["quimqu's fake " + f.stem[-1]] = SC.named(f)
    for f in sorted((grid.ROOT / "sources/controls/hidden/hid2").glob("my fake ?.txt")):
        books[f.stem] = SC.named(f)
    for a in sys.argv[2:]:  # more fakes: NAME=FOLDER
        name, d = a.split("=")
        for f in sorted(pathlib.Path(d).glob("* ?.txt")):
            books[f"{f.stem}, {name}"] = SC.named(f)
    sets = {"second way, scribe 3": lambda p: T.CUR[p] == "B" and hand[p] == "3", "second way, scribe 2": lambda p: T.CUR[p] == "B" and hand[p] == "2", "second way, all": lambda p: T.CUR[p] == "B", "first way": lambda p: T.CUR[p] == "A"}
    jobs = [(s, n, [g[p] for p in g if p in T.DEV and keep(p)]) for s, keep in sets.items() for n, g in books.items()]
    T.cut.__defaults__ = (60000,)
    s = [c for page in T.bible(sys.argv[1])["Bible, German"] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][:18000]
    for way, said in (("B", "second way"), ("A", "first way")):
        V = [g for p, g in books["Voynich"].items() if p in T.DEV and T.CUR[p] == way]
        for n in (20, 40):
            for jumbled in (False, True):
                t = s[:]
                if jumbled:
                    random.Random(5).shuffle(t)
                jobs.append((f"a hidden book copying the {said}", f"German, {n} choices" + (", jumbled" if jumbled else ""), (V, [t[i:i + 2] for i in range(0, len(t), 2)], n, 1)))
    rows = [("pages", "text", "words", *PIECES, "first sign, over a line end", "first two signs, over a line end", "line ends")]
    with cf.ProcessPoolExecutor(12) as ex:
        for q in ex.map(one, jobs):
            rows.append(tuple(q))
            print(*q, sep="\t", flush=True)
    (grid.ROOT / "meaning/two-back-where.tsv").write_text("# written by tools/two-back-where.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
