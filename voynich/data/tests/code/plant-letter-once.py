"""Swap equal numbers of one-use words in matched lengths."""
from collections import Counter
from statistics import mean
import csv
import importlib
import numpy as np
import grid

prior = importlib.import_module("plant-book-reach")
edge = prior.edge
code = edge.made.code.replace("new Writer(T,seed)","new Writer(T,seed,{plantFavorites:rule==='Favorites'})")


def books():
    it = prior.books()
    first = [next(it) for _ in range(5)]
    yield from first
    copies = {src:pages for src,pages,*_ in prior.prior.ranks.prior.test.size.sample()}
    ids = [p for p in copies["ZL"] if min(len(d[p]) for d in copies.values())>=40][:60]
    assert first[0][2]==[copies["ZL"][p] for p in ids]
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    for seed in range(806000,806800,100):
        for rule in ("Usual","Favorites"):
            out = edge.warm.generate(t,seed,rule,w,code)
            pages = edge.words(out,labels)
            yield rule,seed,[pages[p] for p in ids]


def sample(entries,sl):
    words = [w for ws in entries for w in ws[sl]]
    assert len(words)==2400
    f = Counter(words)
    return words,[np.array([i for i,w in enumerate(words) if f[w]==1 and len(w)==k],int) for k in range(4,9)]


def test(words,bins,sizes):
    rng = np.random.default_rng(806)
    c = Counter(x for w in words for x in set(w) if x.isalpha())
    letters = sorted(x for x,v in c.items() if 120<=v<=2280)
    x = np.array([[ch in w for ch in letters] for w in words],dtype=np.int8)
    def score(v):
        d = v.reshape(60,40,-1).sum(axis=1,dtype=np.int32).std(axis=0)
        return np.median(d),np.mean(d)
    observed = score(x)
    draws = []
    for _ in range(499):
        ids = np.concatenate([rng.permutation(pool)[:n] for pool,n in zip(bins,sizes)])
        y = x.copy()
        y[ids] = x[ids.reshape(-1,2)[:,::-1].ravel()]
        draws.append(score(y))
    for label,z,vals in zip(("Middle","Mean"),observed,np.array(draws).T):
        yield [label," ".join(map(str,sizes)),sum(sizes),
               *[round(v,7) for v in (z,vals.mean(),z-vals.mean())],int((vals>=z-1e-9).sum())]


def rows():
    cases = [(src,seed,part,*sample(ws,sl)) for src,seed,ws in books()
             for part,sl in [("Start",slice(40)),("End",slice(-40,None))]]
    sizes = [min(30,min(len(r[-1][i]) for r in cases)//2*2) for i in range(5)]
    for src,seed,part,words,bins in cases:
        for r in test(words,bins,sizes):
            yield [src,seed,part,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-once.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial part test sizes traded real mixed extra matches".split())
        wr.writerows(data)
    for r in data:
        if not r[1]:
            sims = [t[8] for t in data if t[1] and t[2:4]==r[2:4]]
            print(*r,round(mean(sims),6),sum(v>=r[8] for v in sims))
