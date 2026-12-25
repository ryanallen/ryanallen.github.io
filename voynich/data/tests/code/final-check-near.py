"""One more find for the one check on the saved pages (final-check.py): neighboring star paragraphs share whole words, more than the fakes.

    python -X utf8 voynich/tools/final-check-near.py FOLDER             the working pages only: sets the line, says what to expect
    python -X utf8 voynich/tools/final-check-near.py FOLDER --final     the 8 saved star pages, ONE time, with final-check.py --final

Measured: how many times as often the same word of four letters or more comes back in the next paragraph of a page as on pages three or more
leaves away, without the five words that add the most to it. The saved star pages are two sheets, so everything is measured on two sheets: the
six ways to take two of the four working star sheets. The line is the value 95 in 100 of the fakes stay under (21 fakes, six sets each). Both
typed copies have to be over it. Expect: the six sets of the real working pages. Writes meaning/final-check-near-plan.tsv, or
meaning/final-check-near.tsv with --final.
"""
import collections, csv, importlib, itertools, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
SW = importlib.import_module("shared-star-words")
C, M, A, ROOT = SW.C, SW.M, SW.C.A, SW.ROOT
import grid
FILES = {"ZL": "sources/voynich-nu/ZL3b-n.txt", "Takahashi": "sources/voynich-nu/data/IT2a-n.txt"}


def pages_of(path, want):
    """{page: its paragraphs, each a count of its words of four letters or more}."""
    g, k = collections.OrderedDict(), 0
    for t in (ROOT / path).read_text(encoding="utf-8", errors="replace").splitlines():
        q = re.match(r"<([^.>]+)\.([^,>]+),(..)([^>]*)>\s*(.*)", t)
        if q and q[1] in want and q[3][1] == "P":
            k += "<%>" in q[5]
            c = g.setdefault(q[1], collections.OrderedDict()).setdefault(k, collections.Counter())
            c.update(x for x in (tuple(A.eva(w)) for w in grid.words_of(grid.clean(q[5]), False) if re.fullmatch("[a-z]+", w)) if len(x) >= 4)
    return {p: list(v.values()) for p, v in g.items()}


def nearness(P, drop=5):
    leaf = {p: int(re.match(r"f(\d+)", p)[1]) for p in P}
    def rates(out):
        n, f, nn, ff = collections.Counter(), collections.Counter(), 0, 0
        Q = {p: [collections.Counter({w: c for w, c in q.items() if w not in out}) for q in v] for p, v in P.items()}
        for v in Q.values():
            for a, b in zip(v, v[1:]):
                nn += sum(a.values()) * sum(b.values())
                n.update({w: a[w] * b[w] for w in a.keys() & b.keys()})
        T = {p: sum(v, collections.Counter()) for p, v in Q.items()}
        for x, y in itertools.combinations(T, 2):
            if abs(leaf[x] - leaf[y]) >= 3:
                ff += sum(T[x].values()) * sum(T[y].values())
                f.update({w: T[x][w] * T[y][w] for w in T[x].keys() & T[y].keys()})
        return n, f, nn, ff
    n, f, nn, ff = rates(())
    top = sorted(n, key=lambda w: (f[w] * nn / ff - n[w], w))[:drop]
    n, f, nn, ff = rates(set(top))
    return (sum(n.values()) / nn) / (sum(f.values()) / ff)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    final, seen = "--final" in sys.argv, ROOT / "pages/exposure.tsv"
    assert not (final and "tools/final-check-near.py" in seen.read_text(encoding="utf-8")), "the saved pages were already used"
    with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as fh:
        meta = {q["page"]: q for q in csv.DictReader((l for l in fh if l[0] != "#"), delimiter="\t")}
    work = [p for p, q in meta.items() if q["section"] == "S" and q["set"] == "development" and int(re.match(r"f(\d+)", p)[1]) > 102]
    sheets = sorted({meta[p]["sheet"] for p in work})
    sets = [{p for p in work if meta[p]["sheet"] in two} for two in itertools.combinations(sheets, 2)]
    fakes = [f"sources/controls/quimqu-skribe/repo/scribe/manuscript_out/{n}.txt" for n in M.FAKES] + [f"sources/controls/web-fakes/web_{i}.txt" for i in range(16)]
    F = sorted(nearness(pages_of(p, s)) for p in fakes for s in sets)
    line = F[int(.95 * len(F))]
    rows = []
    for copy, path in FILES.items():
        v = sorted(nearness(pages_of(path, s)) for s in sets)
        rows.append(dict(find="near-paragraphs", copy=copy, measured="Same word in the next paragraph against pages far away, without its top five words", must_be=f"over {line:.2f}", because="95 in 100 fakes stay under it", fakes=f"{F[0]:.2f} to {F[-1]:.2f}, middle {F[len(F) // 2]:.2f}", working_pages=", ".join(f"{x:.2f}" for x in v), passes=f"{sum(x > line for x in v)} of {len(v)}"))
        if final:
            x = nearness(pages_of(path, {p for p, q in meta.items() if q["section"] == "S" and q["set"] == "final"}))
            rows[-1].update(saved_pages=f"{x:.2f}", result="holds" if x > line else "fails")
    out = ROOT / f"meaning/final-check-near{'' if final else '-plan'}.tsv"
    out.write_text("# written by tools/final-check-near.py\n" + "\t".join(rows[0]) + "\n" + "".join("\t".join(q.values()) + "\n" for q in rows), encoding="utf-8", newline="\n")
    if final:
        with open(seen, "a", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(f"{p}\tneighboring star paragraphs checked once\t1\ttools/final-check-near.py\n" for p, q in meta.items() if q["section"] == "S" and q["set"] == "final"))
    for q in rows:
        print(*q.values(), sep=" | ")


if __name__ == "__main__":
    main()
