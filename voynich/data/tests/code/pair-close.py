"""Test whether loose alternation survives preserving the local mix of words."""
from collections import defaultdict
import csv
import importlib

import numpy as np
import grid

once = importlib.import_module("first-once")


def scan(keys, words, keep, size, rng):
    valid = np.array([k in keep for k in keys])
    if len(keys)<24:
        return None
    good = np.lib.stride_tricks.sliding_window_view(valid,24).all(axis=1)
    if not good.any():
        return None
    use = np.flatnonzero(valid)
    _,codes,counts = np.unique([words[keys[i]] for i in use],return_counts=True,return_inverse=True)
    consider = np.flatnonzero(counts>=3)
    out = np.zeros((3,size+1),dtype=np.int16)
    if not len(consider):
        return out
    line = np.cumsum([i>0 and k[1]!=keys[i-1][1] for i,k in enumerate(keys)])
    for rule,group in enumerate((np.zeros(len(use)), line[use], use//4)):
        # A random order within each group. The groups are consecutive.
        order = np.argsort(group+rng.random((size,len(use))),axis=1)
        v = np.full((size+1,len(keys)),-1,dtype=int)
        v[0,use] = codes
        v[1:,use] = codes[order]
        signs = np.where(np.arange(len(keys))%2,1,-1)
        for i in consider:
            sums = np.zeros((size+1,len(keys)+1),dtype=np.int32)
            np.cumsum((v==i)*signs,axis=1,out=sums[:,1:])
            val = np.abs(sums[:,24:]-sums[:,:-24])[:,good].max(axis=1)
            out[rule] = np.maximum(out[rule],val)
    return out


def rows():
    books = dict(once.books())
    pos = {name:dict(once.positions(b)) for name,b in books.items()}
    keep = set.intersection(*(set(x) for x in pos.values()))
    layout = defaultdict(list)
    for (p,l),(_,ws) in books["Book"].items():
        layout[p].extend((p,l,i) for i in range(len(ws)))
    for j,(name,words) in enumerate(pos.items()):
        seed = 555000+j
        rng = np.random.default_rng(seed)
        size = 1000 if j==0 else 100
        a = [scan(lst,words,keep,size,rng) for lst in layout.values()]
        peaks = np.stack([x for x in a if x is not None])
        assert len(peaks)==165
        for cutoff in (3,4,5):
            counts = (peaks>=cutoff).sum(axis=0)
            assert len(set(counts[:,0]))==1
            if not j and cutoff==4:
                assert counts[0,0]==15
            for rule,(first,*more) in zip(("Page","Line","Four"),counts,strict=True):
                yield [name,seed,cutoff,rule,first,size,np.mean(more),first-np.mean(more),sum(x>=first for x in more)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/pair-close.tsv").open("w",encoding="utf8",newline="") as out:
        wr = csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("name seed cutoff rule count draws average extra high".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for i,row in enumerate(data[:9]):
        print(row[2:],sum(v[7]>=row[7] for v in data[i+9::9]))
