"""Keep every word length and choice of breaks in place in shuffled columns.

    python tools/maker-sizes.py sources/corpora SCRATCH
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from pathlib import Path
import random
from statistics import median
import sys

columns=importlib.import_module("maker-columns")
blind=columns.blind
draws=200


def locations(layouts,seed):
    rng=random.Random(seed)
    cases=[]
    for i,(offset,(words,pairs,old,new)) in enumerate(layouts):
        for a,b in blind.choose(pairs,old,new,rng):
            if a and b:
                cases.append((i%2,offset+a,offset+b))
    return np.array(cases,dtype=int).reshape((-1,3))


def score(starts,ends,cases):
    n=len(cases)
    assert 0<n<30000
    last=ends[:,cases[:,1:]-1]
    first=starts[:,cases[:,1:]]
    total=np.zeros(len(last),dtype=np.int64)
    for bit in (0,1):
        test=cases[:,0]==bit
        counts=[]
        for v in (last,first):
            stride=int(v.max())+1
            ix=np.arange(len(v))[:,None]*stride
            for k in (0,1):
                keys=v[:,~test,k]+ix
                c=np.bincount(keys.ravel(),minlength=len(v)*stride).astype(np.int64)+1
                counts.append(c[v[:,test,:]+ix[:,:,None]])
        a,b,c,d=counts
        x=a*c
        y=b*d
        assert x.shape==(len(v),int(test.sum()),2)
        total+=np.sum(1+np.sign(x[:,:,0]*y[:,:,1]-x[:,:,1]*y[:,:,0]),axis=1)
    return 50*total/n


def result(pages,seed):
    rng=np.random.default_rng(seed)
    layouts=[]
    words=[]
    pools=defaultdict(list)
    for i,page in enumerate(pages):
        layout=columns.layout(page,False,None)
        layouts.append((len(words),layout))
        for w in layout[0]:
            if w.isalpha():
                pools[i,len(w)].append(len(words))
            words.append(w)
    slots=locations(layouts,seed)
    n=len(slots)
    idx=np.tile(np.arange(len(words),dtype=np.int32),(draws+1,1))
    for group in pools.values():
        if len(group)>1:
            idx[1:,group]=np.array(group)[rng.random((draws,len(group))).argsort(axis=1)]
    starts=np.unique([w[0] for w in words],return_inverse=True)[1]
    ends=np.unique([w[-1] for w in words],return_inverse=True)[1]
    mutable=np.zeros((2,len(words)),dtype=bool)
    for group in pools.values():
        for j,values in enumerate((ends,starts)):
            mutable[j,group]=len(set(values[group]))>1
    fixed=int(np.sum(~(mutable[0,slots[:,1:]-1]|mutable[1,slots[:,1:]]).any(axis=1)))
    scores=score(starts[idx],ends[idx],slots)
    extra=[score(starts[None,:],ends[None,:],other)[0] for i in range(50)
           if len(other:=locations(layouts,seed+10000*(i+1)))]
    return [n,fixed,*[round(float(x),4) for x in
            (scores[0],scores[1:].mean(),min(extra),median(extra),max(extra))],
            int(np.sum(scores[1:]>=scores[0]))]


def main():
    previous={(r["text"],r["book"]):r for r in grid.read_tsv(grid.ROOT/"meaning/maker-columns.tsv")
              if r["order"]=="Original"}
    rows=[]
    for index,(group,tag,pages) in enumerate(columns.samples(Path(sys.argv[2]))):
        r=[group,tag,*result(pages,299+index)]
        ref=previous[group,tag]
        assert r[2]==int(ref["cases"]) and r[4]==float(ref["separate"]),r
        rows.append(r)
        if tag=="ZL":
            print(*r)
    for group in sorted({r[0] for r in rows}):
        part=[r for r in rows if r[0]==group]
        print(group,len(part),[round(median(r[i] for r in part),2) for i in range(2,10)],
              sum(r[-1]<10 for r in part),sum(r[6]>50 for r in part))
    with (grid.ROOT/"meaning/maker-sizes.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text book tries fixed actual mixed low middle high reaches".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
