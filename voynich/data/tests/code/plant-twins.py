"""Compare two short spellings at the same drawing breaks across readings."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from math import comb

import grid
import numpy as np

ext = importlib.import_module("plant-extremes")
ends = importlib.import_module("plant-ends")
target = {"dy","sy"}


def trade(places):
    dist = np.array([1.])
    for counts in places.values():
        middle,other,near,hit = counts
        good = other+hit
        bad = middle+near-good
        den = comb(good+bad,near)
        local = [comb(good,k)*comb(bad,near-k)/den for k in range(near+1)]
        dist = np.convolve(dist,local)
    assert abs(dist.sum()-1)<1e-10
    return dist


def score(src,rule,seed,data,lines,where):
    bypage = defaultdict(lambda: [0]*4)
    counts = np.zeros((3,3),dtype=int)
    hits = {}
    for l in sorted(lines):
        a,b = data[l]
        assert len(a)>1 and b
        for g,words in enumerate((a[1:-1]+b[1:-1],a[-1:],b[-1:] if len(b)>1 else [])):
            for v in words:
                if not v.isalpha() or ext.shape(v)[1]!=2:
                    continue
                counts[g] += [1,int(v=="dy"),int(v=="sy")]
                if g<2:
                    row = bypage[where[l]]
                    row[2*g] += 1
                    row[2*g+1] += int(v in target)
                if g==1 and v in target:
                    hits[l] = v
    prob = trade(bypage)
    obs = len(hits)
    return [src,rule,seed,*counts.ravel(),sum(k*p for k,p in enumerate(prob)),sum(prob[obs:])],hits


def rows():
    t,w,_ = ends.visitor.context()
    pages = {p[0] for p in t["pages"][2:]}
    positions = {l:(p[0],g[0],n) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
                 for n,_,_,g,l in ls if len(g)==1}
    where = {l:x[0] for l,x in positions.items()}
    versions = {(name,"Split" if split else "Join"):{l:v for l,v in d.items() if l in positions}
                for name,split,d in ext.copies(pages)}
    same = set.intersection(*(set(ext.compare(d)) for d in versions.values()))
    assert len(same)==230
    def typed(words):
        data = {}
        for l in same:
            p,j,n = positions[l]
            ws = [words.get((p,l,i),"?") for i in range(n)]
            data[l] = ws[:j],ws[j:]
        return data
    values = [score(name,space,0,v,same,where) for (name,space),v in versions.items()]
    assert values[0]==score("ZL","Join",0,typed(w),same,where)
    agreed = set.intersection(*(set(v.items()) for _,v in values))
    print("shared",len(agreed),"dy",sum(v=="dy" for _,v in agreed),
          "places",len(set.intersection(*(set(v) for _,v in values))),
          "union",len(set.union(*(set(v) for _,v in values))))
    for row,h in values:
        yield row
    def trial(seed):
        words = ends.warm.generate(dict(t,on=False),seed,"Little",w,ends.code)
        return score("Fake","Join",seed,typed(words),same,where)[0]
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[607000+i*100 for i in range(12)])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-twins.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("text rule seed middle md ms near nd ns last ed es expected tail".split())
        for row in data:
            line = [round(float(v),9) if isinstance(v,float) else v for v in row]
            wr.writerow(line)
            print(*line)
