"""Test a fitted bend on round letters left out of the fit."""
from collections import defaultdict
import csv
import importlib
import numpy as np
import grid
from PIL import Image

q=importlib.import_module("round-line")
N=1000


def bend(refs,locations):
    x,y=np.array(refs).T
    t=(x-x.min())/np.ptp(x)
    if len(t)<4 or not np.any((t>=1/3)&(t<=2/3)):
        return
    # Keep just the part of a quadratic that a straight line cannot fit.
    line=np.column_stack((np.ones(len(t)),t))
    adjust=np.linalg.lstsq(line,t*t,rcond=None)[0]
    r=t*t-line@adjust
    size=r@y/(r@r)
    u=(np.array(locations)-x.min())/np.ptp(x)
    return size,u*u-adjust[0]-u*adjust[1]


def line_pairs(rows,refs):
    groups=defaultdict(list)
    for l,x,_,v,_ in rows:
        groups[l].append((x,v))
    for l,g in sorted(groups.items()):
        if len(g)<2:
            continue
        g.sort()
        pair=min(zip(g,g[1:]),key=lambda ab:ab[1][0]-ab[0][0])
        x,y=np.array(pair).T
        fit=bend(refs[l],x)
        if fit:
            yield y,*fit


def effects(pairs,rng):
    z,k,shape=map(np.array,zip(*pairs))
    n=len(z)
    reverse=rng.choice([-1,1],size=(N,n))*k
    other=k[(np.arange(n)+rng.integers(1,n,size=(N,n)))%n]
    guesses=np.vstack([np.zeros(n),k,reverse,other])
    gap=abs(z[None,:,:]-guesses[:,:,None]*shape)
    diff=abs((z[:,0]-z[:,1])-guesses*(shape[:,0]-shape[:,1]))
    return np.stack([gap.mean(axis=(1,2)),diff.mean(axis=1)])


def rows():
    meta=q.height.eligible()
    data=q.positions()
    files=q.height.triples.paths([[(p,) for p in data]])
    assert set(files)==set(data)<=set(meta)
    rng=np.random.default_rng(518)
    by=defaultdict(list)
    for p,path in sorted(files.items()):
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        raw=q.offsets(arr,data[p],rng)
        refs={g[0][0]:v for v,g in data[p]}
        pairs=list(line_pairs(raw,refs))
        if len(pairs)>=2:
            by[meta[p]].append((len(pairs),effects(pairs,rng)))
    for hand,parts in sorted(by.items()):
        v=np.mean([a for _,a in parts],axis=0)
        for label,scores in zip(("From guide","Between holes"),v):
            for rule,sims in zip(("Random direction","Another line"),np.split(scores[2:],2)):
                yield [hand,label,rule,len(parts),sum(n for n,_ in parts),scores[0],scores[1],
                       scores[0]-scores[1],sims.mean(),*np.quantile(sims,[.025,.975]),
                       sum(sims<=scores[1]+1e-9)]


if __name__=="__main__":
    k,f=bend([(x,x*x) for x in range(5)],[1,3])
    assert np.isclose(k,16) and np.allclose(k*f,[-1,-1])
    k,f=bend([(x,3*x+2) for x in range(5)],[1,3])
    assert np.isclose(k,0)
    with (grid.ROOT/"meaning/round-bend.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("hand score rule pages pairs straight bent gain random low high asclose".split())
        for row in rows():
            row=[round(float(x),5) if isinstance(x,float) else x for x in row]
            wr.writerow(row)
            print(*row)
