"""Count stretches with at least one neighboring run and a separate occurrence."""
import csv
import importlib
from itertools import chain,product,groupby

import numpy as np
import grid

prev = importlib.import_module("star-opportunities")


def mark(x):
    return np.any(x[:,1:] & x[:,:-1],axis=1) & ((x[:,0].astype(int)+(x[:,1:] & ~x[:,:-1]).sum(axis=1))>1)


def check():
    for n in range(1,10):
        for row in product([False,True],repeat=n):
            lengths = [len(list(g)) for keep,g in groupby(row) if keep]
            possible = False
            for i in range(sum(row)+1):
                pool = [prev.a]*i+[prev.b]*(sum(row)-i)
                parts = []
                for w in lengths:
                    parts.append(pool[:w])
                    del pool[:w]
                if len({r[2] for r in prev.omit.exact.outcomes(parts)})>1:
                    possible = True
                    break
            assert possible==bool(mark(np.array([row]))[0])


def draw(real,ids,keep,rng,n):
    pair = (ids[:-1]==ids[1:]) & real[:-1] & real[1:]
    fixed = np.r_[pair,False] | np.r_[False,pair] if keep else np.zeros_like(real)
    blocked = fixed.copy()
    if keep:
        blocked[1:] |= fixed[:-1] & (ids[1:]==ids[:-1])
        blocked[:-1] |= fixed[1:] & (ids[1:]==ids[:-1])
    slots = np.flatnonzero(~blocked)
    count = int(real.sum()-fixed.sum())
    size = len(slots)
    adjacent = np.zeros(size,dtype=int)
    if keep and size:
        adjacent[:-1] = (np.diff(slots)==1) & (np.diff(ids[slots])==0)
    ways = np.zeros((size+2,count+1))
    ways[:,0] = 1
    for i in range(size-1,-1,-1):
        ways[i,1:] = ways[i+1,1:]+ways[i+1+adjacent[i],:-1]
    assert ways[0,count]>0 and np.isfinite(ways[0,count])
    out = np.tile(fixed,(n+1,1))
    out[0] = real
    remain = np.full(n,count)
    skip = np.zeros(n,dtype=bool)
    for i,k in enumerate(slots):
        pick = (~skip) & (remain>0) & (rng.random(n)*ways[i,remain]<ways[i+1+adjacent[i],remain-1])
        out[1:,k] = pick
        remain -= pick
        skip = pick if adjacent[i] else False
    assert not remain.any() and (out.sum(axis=1)==real.sum()).all()
    if keep:
        assert np.all(((ids[:-1]==ids[1:]) & out[:,:-1] & out[:,1:])==pair)
    return out


def results(rows,n,rng,keep):
    real = np.array([w in (prev.a,prev.b) for w in chain.from_iterable(rows)])
    ids = np.repeat(np.arange(len(rows)),list(map(len,rows)))
    out = draw(real,ids,keep,rng,n)
    long = set(ids[:-2][(ids[:-2]==ids[2:]) & real[:-2] & real[1:-1] & real[2:]])
    scores = np.zeros((2,n+1),dtype=int)
    start = 0
    for i,r in enumerate(rows):
        hits = mark(out[:,start:start+len(r)])
        scores[0] += hits
        if i not in long:
            scores[1] += hits
        start += len(r)
    return scores


def rows(n=4999):
    sheets,_ = prev.omit.fake.aside.setup()
    labels = sorted(set(sheets.values()))
    reference = {(r["source"],r["spaces"],r["sheet"]):int(r["possible"])
                 for r in grid.read_tsv(grid.ROOT/"meaning/star-opportunities.tsv")}
    for source,space,pages,_,_ in prev.omit.fake.sites.sources():
        for mode in ("All","Singles"):
            rng = np.random.default_rng(722000)
            totals = np.zeros((2,len(labels),n+1),dtype=int)
            for p,s in sorted(sheets.items()):
                totals[:,labels.index(s)] += results([r for _,_,r in pages[p]],n,rng,mode=="Singles")
            assert totals[0,:,0].tolist()==[reference[source,space,s] for s in labels]
            for title,values in zip(("All","Short"),totals):
                total = values.sum(axis=0)
                high = values.max(axis=0)
                yield [source,space,mode,title,*values[:,0],total[0],high[0],n,
                       round(total[1:].mean(),5),int(sum(total[1:]>=total[0])),
                       round(high[1:].mean(),5),int(sum(high[1:]>=high[0]))]


if __name__=="__main__":
    check()
    data = list(rows())
    with (grid.ROOT/"meaning/star-groups.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces move lines t1 t2 t5 t6 total high tries avg hits top wins".split())
        wr.writerows(data)
    for r in data:
        print(*r)
