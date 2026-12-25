"""Move whole leaves to check the five same-sheet comparisons.

    python tools/pages-trade.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
from statistics import mean

fold = importlib.import_module("pages-fold")
apart = fold.apart
grid = apart.grid


def main():
    rng = random.Random(220)
    meta,words = apart.sample()
    order = [r for r in grid.read_tsv(grid.ORDERS) if r["order"]=="present" and r["page"] in meta]
    info = {r["page"]:(r["leaf"],r["sheet"]) for r in order}
    sets = fold.trios(meta,info)
    groups = sorted({meta[p][3] for p,q,r in sets})
    leaves = defaultdict(list)
    for row in sorted(order,key=lambda r:int(r["seq"])):
        p = row["page"]
        if meta[p][3] in groups:
            leaves[row["leaf"]].append((p,row["side"]))
    blocks = defaultdict(list)
    for leaf in leaves.values():
        blocks[tuple((meta[p][:-1],side) for p,side in leaf)].append([p for p,side in leaf])
    types = {p:{w:apart.prob(len(ws),n) for w,n in apart.Counter(ws).items()} for p,ws in words.items()}
    score = {(p,q):sum(t*types[q].get(w,0) for w,t in types[p].items())
             for p in words for q in words if meta[p][:-1]==meta[q][:-1]}
    def compare(assignment):
        totals = defaultdict(list)
        for p,q,r in sets:
            x,y,z = assignment[p],assignment[q],assignment[r]
            totals[meta[p][3]].append(score[x,y]-score[x,z])
        return [sum(totals[g])/len(totals[g]) for g in groups]
    actual = compare({p:p for p in meta})
    tests = []
    for _ in range(20000):
        assignment = {}
        for block in blocks.values():
            for source,dest in zip(block,rng.sample(block,len(block))):
                assignment.update(zip(dest,source))
        tests.append(compare(assignment))
    rows = []
    for omit in [None,*groups]:
        use = [i for i,g in enumerate(groups) if g!=omit]
        avg = lambda v:sum(v[i] for i in use)/len(use)
        wins = lambda v:sum(v[i]>1e-12 for i in use)
        n = sum(avg(row)>=avg(actual)-1e-12 for row in tests)
        k = sum(wins(row)>=wins(actual) for row in tests)
        rows.append([omit or "None",len(use),f"{avg(actual):.4f}",f"{mean(map(avg,tests)):.4f}",
                     wins(actual),len(tests),n,k])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/pages-trade.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("omit groups gap random wins tries high many".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
