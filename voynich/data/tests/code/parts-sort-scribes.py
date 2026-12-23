"""Where does the order of words count? The two-part sorter of parts-sort.py, by way of writing and by scribe, with more trades.

    python voynich/tools/parts-sort-scribes.py      our own fakes from sources/controls/hidden/hid2

For the Voynich in two typed copies, quimqu's five fakes and our five, on the working pages written the second way, those of scribe 2 and of scribe 3
(Lisa Fagin Davis's scribes, pages/text-pages.tsv), and the pages written the first way: across (how much the group of the end of a word helps guess
the start of the next, over its last sign, on pages kept back), the same after words trade places on their page 8 times over, with the spread of the
8, and order, the first less the second. Writes meaning/parts-sort-scribes.tsv.
"""
import sys, importlib, collections, re, csv, pathlib, concurrent.futures as cf
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
import grid
PS = importlib.import_module("parts-sort")
Q, F = PS.Q, PS.F
T = importlib.import_module("texts_all")
code = lambda l: [tuple(F.CUR.get(u, "*") for u in grid.currier_signs(w)) for w in l]


def named(path):
    g = collections.OrderedDict()
    for t in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        q = re.match(r"<([^.>]+)\.[^>]*>\s*(.*)", t)
        if q:
            ws = [w for w in re.split(r"[.]|<->", re.sub(r"<[%$]>", "", q[2])) if w]
            g.setdefault(q[1], []).append(code(ws))
    return g


def voynich(c):
    g = collections.OrderedDict()
    for l in T.copy(c):
        g.setdefault(l["page"], []).append(code(l["w"]))
    return g


def order(job):
    label, name, P, trades = job
    words = collections.Counter(w for page in P for l in page for w in l if len(w) > 1)
    a, b = Q.cut(words)
    at = {w: max(range(1, len(w)), key=lambda i: a[w[:i]] * b[w[i:]]) for w in words}
    parts = lambda P: [(p, [x for w in l for x in ((("start", w[:at[w]]), ("end", w[at[w]:])) if len(w) > 1 else (("whole", w),))]) for p, page in enumerate(P) for l in page if l]
    real = PS.scores(parts(P))[:, 2]
    tr = [PS.scores(parts(PS.traded(P, s)))[:, 2].mean() for s in range(trades)]
    return label, name, sum(len(l) for page in P for l in page), real.mean(), real.std(), np.mean(tr), np.std(tr), real.mean() - np.mean(tr)


if __name__ == "__main__":
    hand = {q["page"]: q["hand"] for q in csv.DictReader(open(grid.ROOT / "pages/text-pages.tsv", encoding="utf-8"), delimiter="\t")}
    books = {"Voynich": voynich("ZL"), "Voynich, second typed copy": voynich("IT")}
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        books["quimqu's fake " + f.stem[-1]] = named(f)
    for f in sorted((grid.ROOT / "sources/controls/hidden/hid2").glob("my fake ?.txt")):
        books[f.stem] = named(f)
    sets = {"second way, all": lambda p: T.CUR[p] == "B", "second way, scribe 2": lambda p: T.CUR[p] == "B" and hand[p] == "2", "second way, scribe 3": lambda p: T.CUR[p] == "B" and hand[p] == "3",
            "first way, all": lambda p: T.CUR[p] == "A"}
    jobs = [(s, n, [g[p] for p in g if p in T.DEV and keep(p)], 8) for s, keep in sets.items() for n, g in books.items()]
    rows = [("pages", "text", "words", "across", "spread", "across_traded", "spread_traded", "order")]
    with cf.ProcessPoolExecutor(12) as ex:
        for q in ex.map(order, jobs):
            rows.append((q[0], q[1], str(q[2]), *(f"{x:.4f}" for x in q[3:])))
            print(*rows[-1], sep="\t", flush=True)
    (grid.ROOT / "meaning/parts-sort-scribes.tsv").write_text("# written by tools/parts-sort-scribes.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")
