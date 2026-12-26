"""Restore the excluded lines and compare words agreed at the same position."""
from collections import Counter
import csv
import importlib

import grid
import numpy as np

length = importlib.import_module("star-same-length")
sites = length.fake.sites


def deals(values,sheets):
    groups = sorted(set(sheets.values()))
    pages = sorted(sheets,key=sheets.get)
    c = Counter(sheets.values())
    a = np.array([values[p] for p in pages])
    start = np.cumsum([0]+[c[g] for g in groups[:-1]])
    sizes = np.array([c[g] for g in groups])
    averages = np.add.reduceat(a,start)/sizes
    mixed = np.random.default_rng(683000).permuted(np.tile(a,(9999,1)),axis=1)
    scores = np.add.reduceat(mixed,start,axis=1)/sizes
    n = np.sum(scores.max(axis=1)>=max(averages)-1e-9)
    return [*np.round(averages,6),groups[np.argmax(averages)],int(n)]


def rows():
    sheets,exclude,_ = length.fake.context()
    sources = list(sites.sources())
    names = {l for _,_,pages,_,_ in sources for p in sheets for l,_,a in pages[p]}
    copies = [d for _,_,d in sites.readings.copies(names)]
    agreed = {p:Counter() for p in sheets}
    allrows = []
    for key,space,pages,_,_ in sources:
        full = {p:Counter(u for _,_,a in pages[p] for u in a) for p in sheets}
        keep = {p:Counter(u for l,_,a in pages[p] if l not in exclude for u in a) for p in sheets}
        minus = {p:Counter({u:n for u,n in full[p].items() if u!=sites.word}) for p in sheets}
        if key=="ZL" and space=="Closed":
            for p in sheets:
                for l,start,a in pages[p]:
                    if len({len(d.get(l,[])) for d in copies})!=1:
                        continue
                    for i,u in enumerate(a,start-1):
                        if all(d[l][i]==u for d in copies):
                            agreed[p][u] += 1
        allrows.extend([(key,space,"Removed",keep),(key,space,"All",full),(key,space,"Word",minus)])
    bound = min(200,min(sum(c.values()) for c in agreed.values()))
    assert bound>0
    allrows.append(("All","Both","Agreed",agreed))
    for key,space,label,freq in allrows:
        minimum = min(sum(c.values()) for c in freq.values())
        for n in sorted({bound,min(200,minimum)}):
            v = {p:length.expected(c,n) for p,c in freq.items()}
            yield [key,space,label,minimum,n,*deals(v,sheets)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-restore.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule least size t1 t2 t5 t6 best hits".split())
        wr.writerows(data)
    print(len(data),Counter(r[-2] for r in data))
    for r in data:
        if r[4]==200 or r[0]=="All" or r[:2]==["ZL","Closed"]:
            print(*r)
