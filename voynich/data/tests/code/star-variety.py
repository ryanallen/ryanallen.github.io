"""Compare whole star sheets on variety with the selecting word set aside."""
from collections import Counter
import csv
import importlib
import itertools
from math import comb

import grid
import numpy as np

aside = importlib.import_module("star-set-aside")
signs = importlib.import_module("plant-join").signs


def allocations(means,sizes,limit):
    # Count layouts reaching the threshold on any sheet by inclusion and exclusion.
    def hits(n):
        return [sum(1<<i for i in g) for g in itertools.combinations(range(len(means)),n)
                if sum(means[i] for i in g)/n>=limit-1e-9]
    choices = {n:hits(n) for n in set(sizes)}
    def ways(total,rest):
        v = 1
        for n in rest:
            v *= comb(total,n)
            total -= n
        return v
    def disjoint(take,busy):
        if not take:
            return 1
        return sum(disjoint(take[1:],busy|mask) for mask in choices[take[0]] if not (busy&mask))
    full = ways(len(means),sizes)
    extreme = 0
    for n in range(1,len(sizes)+1):
        for idx in itertools.combinations(range(len(sizes)),n):
            take = [sizes[i] for i in idx]
            rest = [s for i,s in enumerate(sizes) if i not in idx]
            extreme += (-1)**(n+1)*disjoint(take,0)*ways(len(means)-sum(take),rest)
    assert 0<=extreme<=full
    return full,extreme


def compare(pages,sheets,exclude):
    by = {p:Counter(u for l,_,a in pages[p] if l not in exclude for u in a) for p in sheets}
    for p,s in sheets.items():
        count = by[p]
        n = sum(count.values())
        c = Counter()
        for q,t in sheets.items():
            if s!=t:
                c.update(by[q])
        top = sorted(c,key=lambda k:(-c[k],k))[:10]
        rare = sum(v for u,v in count.items() if u not in c)
        once = sum(v==1 for v in count.values())
        length = sum(v*len(signs(u)) for u,v in count.items())/n
        common = sum(count[u] for u in top)
        selected = sum(a.count(aside.sites.word) for _,_,a in pages[p])
        yield [p,s,n,aside.measure(pages[p],exclude)[2],100*rare/n,length,100*common/n,100*once/n,selected]


def rows():
    sheets,_ = aside.setup()
    sources = list(aside.sites.sources())
    names = {l for _,_,pages,_,_ in sources for p in sheets for l,_,a in pages[p]}
    exclude = {l for _,_,d in aside.sites.readings.copies(names) for l,a in d.items() if aside.sites.word in a}
    assert len(exclude)==122
    for key,space,pages,_,_ in sources:
        a = list(compare(pages,sheets,exclude))
        stats = {s:np.mean([r[3:] for r in a if r[1]==s],axis=0) for s in sorted(set(sheets.values()))}
        best = max(v[0] for v in stats.values())
        sizes = sorted(Counter(sheets.values()).values())
        assert sizes==[3,3,4,4]
        total,extreme = allocations([r[3] for r in a],sizes,best)
        print(key,space,max(stats,key=lambda k:stats[k][0]),round(best,3),total,extreme,round(extreme/total,6))
        if key=="ZL" and space=="Closed":
            for s,value in stats.items():
                print(s,value.round(4))
        for r in a:
            yield [key,space,*r,total,extreme]


if __name__=="__main__":
    assert allocations([1,2,3,4],[2,2],3.5)==(6,2)
    assert allocations([1,2,3,4],[2,2],1)==(6,6)
    data = list(rows())
    with (grid.ROOT/"meaning/star-variety.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces page sheet words variety unique length common once qokeey total high".split())
        for row in data:
            wr.writerow([*row[:5],*[round(v,7) for v in row[5:10]],*row[10:]])
