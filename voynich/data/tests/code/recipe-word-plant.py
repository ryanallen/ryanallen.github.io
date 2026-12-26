"""Swap a chosen successor into place in made-up pages and measure detection."""
import csv
import importlib
from collections import Counter
import numpy as np
import grid

eight = importlib.import_module("recipe-word-eight")
prior = eight.languages.prior


def plan(entries):
    candidates = {}
    for i,ws in enumerate(entries):
        for j,w in enumerate(ws[:-1]):
            candidates.setdefault(w,{}).setdefault(i//4,(i,j+1))
    w = min(candidates,key=lambda k:(-len(candidates[k]),k))
    places = list(candidates[w].values())[:8]
    assert len(places)==8
    counts = Counter(u for i,j in places for u in set(entries[i]) if u!=w)
    u = min(counts,key=lambda v:(-counts[v],v))
    return w,u,[places[k] for k in np.random.default_rng(839).permutation(8)]


def rows():
    for src,num,entries in prior.cases():
        if not num:
            continue
        w,u,spots = plan(entries)
        for goal in range(0,9,2):
            new = [list(ws) for ws in entries]
            moved = 0
            for i,j in spots[:goal]:
                if u in new[i] and new[i][j]!=u:
                    k = new[i].index(u)
                    new[i][j],new[i][k] = new[i][k],new[i][j]
                    moved += 1
            assert all(Counter(a)==Counter(b) for a,b in zip(entries,new))
            n = sum(new[i][j]==u for i,j in spots)
            tests = list(prior.measure(new))
            top = max(tests,key=lambda r:r[7])
            score = next(r for r in tests if r[0]==w)
            result = eight.test(new)
            yield [src,num,w,u,goal,moved,n,score[7],top[0],top[7],top[-1],*result[-2:]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-word-plant.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run word next goal moved after gain best high mixes extra any".split())
        wr.writerows(data)
    for goal in range(0,9,2):
        sub = [r for r in data if r[4]==goal]
        print(goal,len(sub),Counter(r[6] for r in sub),sum(r[10]<=24 for r in sub),
              sum(r[12]<=24 for r in sub),sum(r[2]==r[8] and r[10]<=24 for r in sub))
