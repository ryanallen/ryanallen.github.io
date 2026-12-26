"""Trade the double label while keeping the real words beside qokeey runs."""
from collections import Counter,defaultdict
import csv
import importlib
from math import comb
import random

import grid

near = importlib.import_module("star-before")


def runs(pages):
    w = near.key
    for p in sorted(pages):
        for line,start,a in pages[p]:
            for i,u in enumerate(a):
                if u!=w or (i and a[i-1]==w):
                    continue
                end = i+1
                while end<len(a) and a[end]==w:
                    end += 1
                assert end-i<=2
                yield p,line,a[i-1] if i else "",a[end] if end<len(a) else "",end-i==2


def count(selected):
    tally = Counter((side,u) for _,_,x,y,_ in selected for side,u in enumerate((x,y)) if u)
    return tally[0,near.target],max(tally.values())


def measure(items,mode):
    which = [r for r in items if r[-1]]
    obs,peak = count(which)
    lines = " ".join(l for p,l,x,y,t in which if x==near.target)
    assert obs==peak==3
    before = [r for r in items if r[2]]
    n,k,m = len(before),sum(x==near.target for p,l,x,y,t in before),sum(t for p,l,x,y,t in before)
    exact = sum(comb(k,i)*comb(n-k,m-i) for i in range(obs,min(k,m)+1))/comb(n,m)
    groups = defaultdict(list)
    for p,l,x,y,t in items:
        groups[p if mode=="Page" else "",bool(x),bool(y)].append((p,l,x,y,t))
    take = [(g,sum(t for p,l,x,y,t in g)) for g in groups.values() if any(r[-1] for r in g)]
    direct = broad = 0
    rng = random.Random(701000)
    for _ in range(9999):
        v,b = count([r for g,s in take for r in rng.sample(g,s)])
        direct += v>=obs
        broad += b>=peak
    return [mode,n,k,m,obs,round(100*exact,6),direct,broad,lines]


def rows():
    for name,space,pages,_,_ in near.sites.sources():
        items = list(runs(pages))
        for mode in ["All","Page"]:
            yield [name,space,*measure(items,mode)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-trade-double.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces mode seen chedy doubles hits exact direct broad lines".split())
        wr.writerows(data)
    for r in data:
        print(*r)
