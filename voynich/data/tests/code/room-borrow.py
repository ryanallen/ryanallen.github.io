"""Write nonsense with widths and spaces from the word before the last.

    python tools/room-borrow.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

copies=importlib.import_module("room-copies")
last=copies.back.last
near=last.recheck.near
N=near.N


def supply(mode):
    pools=defaultdict(list)
    for p,l,_,flags,v in copies.sample():
        if mode=="Agreed" and not flags["Both ways"]:
            continue
        if mode=="Omit long" and l=="f107r.24":
            continue
        pools[p].append(v[[0,2]])
    assert len(pools)==11
    return {p:np.array(v) for p,v in sorted(pools.items())}


def draw(rng,pairs,starts,target,together):
    widths,spaces=pairs.T
    assert min(spaces)>=0 and min(widths)>0
    rows=[]
    pending=rng.choice(widths,N)
    for x in starts:
        aim=target+rng.uniform(-.5,.5,N)
        used=x+pending
        assert (used<aim).all()
        ink=pending.copy()
        end=pending.copy()
        gap=np.zeros(N)
        active=np.ones(N,dtype=bool)
        while active.any():
            ids=np.flatnonzero(active)
            index=rng.integers(len(widths),size=len(ids))
            skip=rng.integers(len(widths),size=len(ids))
            word=widths[index]
            blank=spaces[index if together else skip]
            extra=used[ids]+word+blank-aim[ids]
            take=extra<aim[ids]-used[ids]
            keep=ids[take]
            used[keep]+=word[take]+blank[take]
            ink[keep]+=word[take]
            gap[keep]=blank[take]
            end[keep]=word[take]
            active[ids[extra>0]]=False
            pending[ids[~take]]=word[~take]
            after=ids[(extra>0)&take]
            pending[after]=rng.choice(widths,len(after))
        assert (gap>0).all()
        rows.append([used,aim,ink,end,gap,(used>aim).astype(float)])
    return np.array(rows).transpose(1,0,2)


def score(draw,limit):
    d=draw.copy()
    extra=np.maximum(d[0]-d[1],0)
    change=np.minimum(extra,d[4])
    if limit!="Close":
        change=np.minimum(change,limit)
    d[0]-=change
    d[4]-=change
    return near.scores(d,2)[:4]


def inputs():
    ends,_=last.eleven.measure()
    for p,part,truth,base in near.samples():
        if part=="Check":
            aim=np.median([x/u for x,b,u in ends[p].values()])
            yield p,base[2],aim


def target():
    seen,_=last.measures()
    return np.array([*last.recheck.target()[:2],*np.mean([last.averages(v.values(),False)
                                                         for v in seen.values()],axis=0)])


def main():
    t=target()
    print("Target",t)
    rows=[]
    data=list(inputs())
    for mode in ("All","Omit long","Agreed"):
        pools=supply(mode)
        for paired in (False,True):
            rng=np.random.default_rng(373)
            pages=[draw(rng,pools[p],starts,aim,paired) for p,starts,aim in data]
            for limit in (0,.125,"Close"):
                made=near.combine([score(d,limit) for d in pages])
                counts=last.recheck.counts(made,t)
                good=np.abs(made-t[:,None])<=np.array([.1,1,.1,.25])[:,None]
                row=[mode,sum(map(len,pools.values())),"Yes" if paired else "No",limit,*t,*np.median(made,axis=1),
                     *good.sum(axis=1),*counts]
                rows.append([round(float(x),5) if isinstance(x,float) else x for x in row])
                print(*rows[-1][:4],*rows[-1][8:])
    with (grid.ROOT/"meaning/room-borrow.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool n pair limit edge count gap width made clump space end a b c d two three four".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
