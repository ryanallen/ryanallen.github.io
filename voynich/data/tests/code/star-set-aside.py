"""Compare star pages after excluding every line with the word that selected them."""
from collections import Counter
import csv
import importlib
import itertools
from math import comb

import grid
import numpy as np

sites = importlib.import_module("star-double-sites")


def setup():
    t,w,_ = sites.other.around.warm.long.layout()
    sheets = {p[0]:p[1] for p in t["pages"] if p[4]=="stars" and p[2]=="B" and p[3]=="3"}
    chosen = {r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/star-double-sites.tsv")
              if r["source"]=="ZL" and r["spaces"]=="Closed" and int(r["doubles"])>0}
    assert len(sheets)==14 and len(chosen)==7 and chosen<=sheets.keys()
    return sheets,chosen


def measure(parts,exclude):
    keep = [(l,a) for l,_,a in parts if l not in exclude]
    freq = Counter(u for _,a in keep for u in a)
    n = sum(freq.values())
    if n<200:
        return None
    total = comb(n,200)
    unique = sum(1-comb(n-k,200)/total for k in freq.values())
    def rate(offsets):
        yes = places = 0
        for _,a in keep:
            for d in offsets:
                places += max(len(a)-d,0)
                yes += sum(x==y for x,y in zip(a,a[d:]))
        return 100*yes/places
    return [len({l for l,_ in keep}),n,unique,rate([1]),rate(range(2,6))]


def tests(values,sheets,chosen):
    pages = sorted(sheets)
    data = np.array([values[p][2:] for p in pages])
    mask = np.array([p in chosen for p in pages])
    use = [sheets[p] for p in pages]
    def gap(a):
        return data[a].mean(0)-data[~a].mean(0)
    actual = gap(mask)
    matches = np.zeros(3,int)
    constrained = np.zeros(3,int)
    n = m = 0
    want = Counter(sheets[p] for p in chosen)
    for pick in itertools.combinations(range(len(pages)),len(chosen)):
        z = np.zeros(len(pages),bool)
        z[list(pick)] = True
        tail = np.abs(gap(z))>=np.abs(actual)-1e-10
        matches += tail
        n += 1
        if Counter(use[i] for i in pick)==want:
            constrained += tail
            m += 1
    assert n==3432
    return actual,n,matches,m,constrained


def rows():
    sheets,chosen = setup()
    t,_,_ = sites.other.around.warm.long.layout()
    names = {l for p,ls in zip(t["pages"],t["lines"],strict=True)
             if p[0] in sheets for _,_,_,_,l in ls}
    raw = {(key,space):{l for l,a in d.items() if sites.word in a} for key,space,d in sites.readings.copies(names)}
    for key,space,pages,_,missing in sites.sources():
        assert not missing
        excluded = set.union(*raw.values())
        values = {p:measure(pages[p],excluded) for p in sheets}
        assert all(values.values()) and not any(sites.word in a for p in sheets for l,_,a in pages[p] if l not in excluded)
        for p,v in values.items():
            yield [key,space,p,sheets[p],int(p in chosen),*v]
        diff,n,hit,m,same = tests(values,sheets,chosen)
        print(key,space,"diff",diff.round(5),n,hit,m,same)
        if (key,space)==("ZL","Closed"):
            print("Excluded",len(excluded))
            for drop in ["-",*sorted(set(sheets.values()))]:
                a,b = [np.mean([v[2:] for p,v in values.items() if (p in chosen)==c and sheets[p]!=drop],axis=0)
                       for c in (True,False)]
                print(drop,a.round(5),b.round(5),(a-b).round(5))


if __name__=="__main__":
    with (grid.ROOT/"meaning/star-set-aside.tsv").open("w",encoding="utf8",newline="") as f:
        data = list(rows())
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces page sheet chosen lines words distinct adjacent near".split())
        for r in data:
            wr.writerow([*r[:7],*[round(x,8) for x in r[7:]]])
