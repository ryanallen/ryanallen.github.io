"""Pair whole leaves every possible way and keep front and back together."""
from itertools import combinations,product
from collections import Counter,defaultdict
from statistics import mean
import importlib
import csv
import numpy as np
import grid

trial = importlib.import_module("bath-letter-choices")
prior = trial.prior


def pairings(items):
    if not items:
        yield []
        return
    for j in range(1,len(items)):
        for more in pairings(items[1:j]+items[j+1:]):
            yield [(items[0],items[j]),*more]


def scores(pages,names,mode):
    leaves = defaultdict(list)
    for p in pages:
        leaves[p[:-1]].append(p)
    assert len(leaves)==8 and all([p[-1] for p in ps]==["r","v"] for ps in leaves.values())
    pairs = list(combinations(leaves,2))
    proper = [(a,b) for a,b in pairs if names[a+"r"]==names[b+"r"]]
    assert len(proper)==4
    arrangements = list(pairings(list(leaves)))
    assert len(arrangements)==105 and proper in arrangements
    sections = [{p:ws[-144:][i:i+36] for p,ws in pages.items()} for i in range(0,144,36)]
    results = []
    for i,sub in enumerate(sections):
        bg = sub if mode=="Inside" else {p:[w for j,b in enumerate(sections) if j!=i for w in b[p]] for p in pages}
        total = Counter(w for ws in sub.values() for w in ws)
        freq = Counter(w for ws in bg.values() for w in ws)
        vec = {w:np.array([int(c in w) for c in trial.apart.letters]) for w in set(total)|set(freq)}
        rates,singles = {},{}
        for p in pages:
            ref = [vec[w] for w in bg[p] if freq[w]>1 and total[w]!=1]
            assert ref
            rates[p] = sum(ref),len(ref)
            singles[p] = [w for w in sub[p] if total[w]==1]
        per = {}
        for a,b in pairs:
            values = []
            for p,q in product(leaves[a],leaves[b]):
                x,m = rates[p]
                y,n = rates[q]
                test = [vec[u]-vec[v] for u in singles[p] for v in singles[q] if len(u)==len(v)]
                if test:
                    values.append(50+50*np.sign(np.array(test)@(x*n-y*m)).mean())
            assert values
            per[a,b] = mean(values)
        check = dict(prior.sheets(sub,names,bg))
        assert abs(mean(v[0] for v in check.values())-mean(per[k] for k in proper))<1e-8
        results.append(per)
    v = {k:mean(row[k] for row in results) for k in pairs}
    same = mean(v[k] for k in proper)
    other = mean(v[k] for k in pairs if k not in proper)
    mixes = np.array([mean(v[k] for k in arrangement) for arrangement in arrangements])
    return [*[round(z,6) for z in (same,other,other-same,mixes.mean())],int((mixes<=same+1e-9).sum())]


def rows():
    starts = range(833000,834200,100)
    for cases in (prior.prior.cases("biological",starts),trial.cases("biological",starts)):
        for src,seed,pages,names in cases:
            if src=="Base":
                continue
            for mode in ("Inside","Outside"):
                yield [src,seed,mode,*scores(pages,names,mode)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/bath-letter-fold.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial test same other gain mixed low".split())
        wr.writerows(data)
    for r in data[:6]:
        print(*r,*(sum(t[0]==k and t[2]==r[2] and t[5]<=r[5] for t in data) for k in ("Usual","End","Letters")))
    for k in ("Usual","End","Letters"):
        print(k,*[round(mean(r[5] for r in data if r[0]==k and r[2]==s),4) for s in ("Inside","Outside")])
