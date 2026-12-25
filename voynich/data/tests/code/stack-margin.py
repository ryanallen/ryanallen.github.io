"""Do matching line starts line up better than other starts on their page?

    python tools/stack-margin.py sources/corpora
"""
from collections import defaultdict
import csv
from fractions import Fraction
import importlib
from math import prod

w = importlib.import_module("stack-width")
grid = w.grid


def pairs(rows, boxes):
    locs, width = w.starts(rows, boxes)
    if not width:
        return []
    starts = {r[1]:r for r in locs if r[2]==0}
    out = []
    for i,a in starts.items():
        b = starts.get(i+1)
        if b is None or a[4]>=b[4]:
            continue
        flags = (rows[i]["start"],rows[i+1]["start"])
        out.append((i, flags, a[0]==b[0], abs(a[3]-b[3])/width))
    return out


def main():
    meta = {r["page"]:r["currier"] for r in grid.read_tsv(grid.HOLDOUT)
            if r["set"]=="development" and r["currier"]=="B"}
    boxes = w.b.boxes(meta)
    pages = defaultdict(list)
    for row in grid.read_voynich():
        if row["page"] in meta and row["unit"]=="P" and not row["sequence"] and w.b.edge.signs(row):
            pages[row["page"]].append(row)
    out = []
    for key,rows in sorted(pages.items()):
        items = pairs(rows,boxes[key])
        for i,flags,same,delta in items:
            if same:
                other = [(j,gap) for j,status,match,gap in items if not match and flags==status]
                for label,limit in (("Same page",len(rows)),("Within five lines",5)):
                    gaps = [gap for j,gap in other if abs(j-i)<=limit]
                    out.append([label,key,rows[i]["locus"],rows[i+1]["locus"],f"{delta:.3f}",
                                len(gaps),*[sum(x<=cut for x in gaps) for cut in w.TOL]])
    assert len(out)==12 and len(set(r[1] for r in out))==6 and all(float(r[4])<=.5 for r in out)
    for label in ("Same page","Within five lines"):
        group = [r for r in out if r[0]==label and r[5]]
        for c in range(6,9):
            chances = [Fraction(r[c],r[5]) for r in group]
            print(label,w.TOL[c-6],len(group),float(sum(chances)),float(prod(chances)))
    with (grid.ROOT/"meaning/stack-margin.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("scope page top bottom distance others half one two".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
