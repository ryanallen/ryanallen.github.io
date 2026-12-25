"""Star paragraphs near each other start alike (star-openers.py). Is that the page, the leaf or the sheet?

    python -X utf8 voynich/tools/star-openers-where.py          writes meaning/star-openers-where.tsv

Every two paragraphs of the working star pages: do their first words share the first two letters, tall letter off? The share for two paragraphs
next to each other, further apart on one page, on the two sides of a leaf, on the two halves of a sheet, and on different sheets. Luck: each
share again with whole pages keeping their paragraphs but the pages' places in the book dealt out at random (2,000 times), for the leaf and the
sheet; and with each page's paragraphs in random order, for the neighbors.
"""
import csv, importlib, itertools, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
A = importlib.import_module("plant-abc")
ROOT, N = A.ROOT, 2000


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    r, rows = random.Random(12), []
    with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as f:
        meta = {q["page"]: q for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t")}
    f = lambda w: A.FORMS["first two letters, tall letter taken off"](A.eva(w))
    for copy in ("ZL", "IT"):
        W = {p: [f(w) for w in ws] for p, ws in A.stars(copy)[0].items()}
        pp = list(W)
        def where(a, b):
            if a[:-1] == b[:-1]:
                return "two sides of a leaf"
            return "two halves of a sheet" if meta[a]["sheet"] == meta[b]["sheet"] else "different sheets"
        kinds = {}
        for a, b in itertools.combinations(pp, 2):
            kinds.setdefault(where(a, b), []).append((a, b))
        M = {(a, b): sum(x == y for x in W[a] for y in W[b]) for a in pp for b in pp if a != b}
        def cross(pairs, at):
            s = sum(M[at[a], at[b]] for a, b in pairs)
            return s / sum(len(W[at[a]]) * len(W[at[b]]) for a, b in pairs)
        for k, pairs in sorted(kinds.items()):
            real, luck = cross(pairs, {p: p for p in pp}), []
            for _ in range(N):
                q = pp[:]
                r.shuffle(q)
                luck.append(cross(pairs, dict(zip(pp, q))))
            rows.append((copy, k, sum(len(W[a]) * len(W[b]) for a, b in pairs), f"{real:.3f}", f"{sum(luck) / N:.3f}", f"{(sum(x >= real for x in luck) + 1) / (N + 1):.4f}"))
        def near(P):
            c = [[0, 0], [0, 0]]
            for q in P:
                for i, j in itertools.combinations(range(len(q)), 2):
                    c[j - i > 1][0] += 1
                    c[j - i > 1][1] += q[i] == q[j]
            return c
        real, luck = near(W.values()), [near([r.sample(q, len(q)) for q in W.values()]) for _ in range(N)]
        for i, k in enumerate(("next to each other on a page", "further apart on a page")):
            v = real[i][1] / real[i][0]
            l = [x[i][1] / x[i][0] for x in luck]
            rows.append((copy, k, real[i][0], f"{v:.3f}", f"{sum(l) / N:.3f}", f"{(sum(x >= v for x in l) + 1) / (N + 1):.4f}"))
    (ROOT / "meaning/star-openers-where.tsv").write_text("# written by tools/star-openers-where.py\ncopy\twhere\tpairs\tsame\tluck\tp\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")
    for q in rows:
        print(*q, sep=" | ")


if __name__ == "__main__":
    main()
