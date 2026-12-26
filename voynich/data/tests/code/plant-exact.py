"""Average over all equal contributions and draws from each group of pages."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from functools import lru_cache
import importlib
from itertools import combinations, product
from math import comb, fsum

import grid
import numpy as np

equal = importlib.import_module("plant-equal")
both = equal.both
other = equal.other


@lru_cache(None)
def weights(k,n,v):
    return np.array([comb(k,t)*comb(n-v,t)/comb(n,t) for t in range(k+1)])


@lru_cache(None)
def rest(k,n):
    return np.array([float(comb(k*n,k-t)) for t in range(k+1)])


@lru_cache(50000)
def repeat(k,pages,seen):
    if sum(v for n,v in seen)==1:
        return 0.
    poly = weights(k,*seen[0])
    for n,v in seen[1:]:
        poly = np.convolve(poly,weights(k,n,v))[:k+1]
    absent = np.dot(poly,rest(k,pages-len(seen)))/comb(k*pages,k)
    expected = fsum(k*v/n for n,v in seen)/pages
    return expected - 1 + absent


def average(group,k=40):
    hits = defaultdict(list)
    for ws in group:
        assert len(ws)>=k
        for w,v in Counter(ws).items():
            hits[w].append((len(ws),v))
    return fsum(repeat(k,len(group),tuple(sorted(row))) for row in hits.values())


def measure(words,pages):
    by = defaultdict(list)
    for (p,l,i),w in words.items():
        by[p].append(w)
    sheets, piles = defaultdict(list), defaultdict(list)
    for i,(p,s) in enumerate(pages):
        sheets[i//39,s].append(by[p])
        piles[i//39].append(by[p])
    page = fsum(average([ws]) for ws in by.values())/len(by)
    sheet = fsum(average(g)*len(g) for g in sheets.values())/len(by)
    pile = fsum(average(g)/2 for g in piles.values())
    return np.array([page-sheet,sheet-pile,page])


def rows():
    t,w,s = other.long.layout()
    t,w,_ = other.warm.subset(t,"Plants",w,s)
    pages = [(p[0],p[1]) for p in t["pages"][2:]]
    with (grid.ROOT/"meaning/plant-equal.tsv").open(encoding="utf8") as f:
        previous = {(r["rule"],r["seed"]):[float(r[k]) for k in ["page","sheet","total","old"]]
                    for r in csv.DictReader(f,delimiter="\t")}

    def score(rule,seed,words):
        old = previous[rule,str(seed)]
        now = measure(words,pages)
        assert abs(now[2]-old[3])<.000006
        return [rule,seed,*now,*(now-old[:3])]

    yield score("Book","-",w)

    def trial(pair):
        seed,rule = pair
        return score(rule,seed,other.warm.generate(t,seed,rule,w,both.node))

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(566000+i,rule) for i in range(24) for rule in both.rules])


if __name__ == "__main__":
    for pages in [["xxxy","abx","xxabc"],["aaaa","bbbb"],["aaab","abc","bba","bbbb"]]:
        for k in [1,2,3]:
            expected = np.mean([k-len(set(draw))
                                for selected in product(*(combinations(ws,k) for ws in pages))
                                for draw in combinations(sum(selected,()),k)])
            assert np.isclose(expected,average(pages,k))
    data = list(rows())
    with (grid.ROOT/"meaning/plant-exact.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed page sheet total dp ds dt".split())
        for row in data:
            wr.writerow([round(float(v),7) if isinstance(v,float) else v for v in row])
    print(data[0])
    v = {rule:np.array([r[2:] for r in data if r[0]==rule]) for rule in both.rules}
    for rule,x in v.items():
        print(rule,np.median(x,0).round(6),abs(x[:,3:]).max(0))
        print("Sheet closer",(abs(v["Sheet"][:,:3]-data[0][2:5]) < abs(x[:,:3]-data[0][2:5])).sum(0))
