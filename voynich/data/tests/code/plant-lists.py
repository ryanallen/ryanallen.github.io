"""Score lists of short spellings on other sheets, keeping length and page fixed."""
from collections import defaultdict
import csv
import importlib

import grid
import numpy as np

ends = importlib.import_module("plant-ends")


def score(points,size,omit,seed,reps=999):
    by = defaultdict(list)
    sheets = {}
    kinds = {}
    for page,sheet,place,word,n in points:
        if n!=size or (omit and word in ("dy","sy")):
            continue
        by[page].append((place,kinds.setdefault(word,len(kinds))))
        sheets.setdefault(sheet,len(sheets))
    pages = {p:sheets[s] for p,s,_,_,_ in points if p in by}
    rng = np.random.default_rng(625000+seed+10*size+int(omit))
    counts = np.zeros((reps+1,3,len(sheets),len(kinds)),dtype=np.int32)
    for page,pairs in by.items():
        g,x = np.array(pairs).T
        hist = np.vstack([x,x[rng.random((reps,len(x))).argsort(axis=1)]])
        np.add.at(counts,(np.arange(reps+1)[:,None],g,pages[page],hist),1)
    test = counts[:,1]
    n = test[0].sum()
    assert np.all(test.sum(axis=(1,2))==n) and n
    train = counts.sum(axis=2,keepdims=True)-counts
    total = train.sum(axis=1)
    prior = total/total.sum(axis=2,keepdims=True)
    pred = (train+10*prior[:,None])/(train.sum(axis=3,keepdims=True)+10)
    def loss(p):
        return (test.sum(axis=2)*(1+(p*p).sum(axis=2))-2*(p*test).sum(axis=2)).sum(axis=1)/n
    base = loss(prior)
    gain = np.stack([base-loss(pred[:,i]) for i in range(3)])
    best = gain.max(axis=0)
    for name,values in zip(["Middle","Picture","End","Best"],[*gain,best],strict=True):
        yield [seed,size,"Others" if omit else "All",name,n,int((test[0].sum(1)>0).sum()),
               *np.round([base[0],base[0]-values[0],values[0],values[1:].mean()],7),
               int(sum(values[1:]>=values[0]-1e-12))]


def trial(t,w,seed=0,reps=999):
    pts = [(p,t["pages"][p+2][1],g,w[k],ends.warm.long.unused.shape(w[k])[1])
           for p,g,k in ends.places(t,w)]
    for length,omit in [(1,False),(2,False),(2,True)]:
        yield from score(pts,length,omit,seed,reps)


if __name__=="__main__":
    t,w,_ = ends.visitor.context()
    data = list(trial(t,w))
    with (grid.ROOT/"meaning/plant-lists.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed signs group source count sheets pooled error gain mixed higher".split())
        wr.writerows(data)
    for r in data:
        print(*r)
