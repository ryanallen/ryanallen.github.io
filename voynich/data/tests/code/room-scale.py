"""Compare a ruler from the same line to one traded with another line.

    python tools/room-scale.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from collections import defaultdict
from itertools import combinations

inside=importlib.import_module("room-inside")
N=5000


def check(samples,info,n):
    rng=np.random.default_rng(404)
    scales=[]
    locs={}
    pages=defaultdict(list)
    for p,_,w,v in samples:
        for a in v:
            l=a[1]
            if info[l][1]>=n:
                assert l not in locs
                locs[l]=len(scales)
                pages[p].append(len(scales))
                scales.append(info[l][0]/a[5])
    scales=np.array(scales)
    shuffled=np.tile(scales,(N,1))
    for ids in pages.values():
        shuffled[:,ids]=rng.permuted(shuffled[:,ids],axis=1)
    results=defaultdict(lambda:np.zeros((3,N)))
    counts=defaultdict(int)
    for p,_,w,v in samples:
        use=[a for a in v if a[1] in locs]
        if len(use)<2:
            continue
        unit=v[0][5]
        ids=[locs[a[1]] for a in use]
        factor=scales[ids]
        ends=np.array([a[3] for a in use])/unit
        real=np.array([a[3]-a[2] for a in use])/unit
        noise=rng.normal(1,.05,(N,len(use)))*real.mean()
        models={"Measured":np.broadcast_to(real,noise.shape),"No rule":noise,
                "Whole line":noise*factor,"Last only":noise*(1-.05*(ends-ends.mean()))}
        for i,j in combinations(range(len(use)),2):
            parts=["All"]
            if use[i][0]!=use[j][0]:
                parts.append("Across")
            for mode,width in models.items():
                assert np.all(width>0)
                for tag in parts:
                    counts[mode,tag]+=1
                    weight=(ends[j]-ends[i])/len(use)
                    for k,values in enumerate([width,width/factor,width/shuffled[:,ids]]):
                        results[mode,tag][k]+=weight*(values[:,j]-values[:,i])
    return counts,results


def main():
    samples=list(inside.across.sample())
    info=inside.inner(samples)
    prev=list(grid.read_tsv(grid.ROOT/"meaning/room-inside.tsv"))
    rows=[]
    for n in (1,3,5):
        counts,results=check(samples,info,n)
        for (mode,tag),(page,own,mixed) in results.items():
            if mode=="Measured":
                for k,t in (("Word",page),("Adjusted",own)):
                    r=next(r for r in prev if r["part"]==tag and r["minimum"]==str(n) and r["measure"]==k)
                    assert np.allclose(t,float(r["score"]),atol=.000001)
            row=[n,mode,tag,counts[mode,tag],*np.quantile(page,[.025,.5,.975]),
                 *np.quantile(own,[.025,.5,.975]),*np.quantile(mixed,[.025,.5,.975]),N,
                 sum(mixed>=own-1e-9),sum(abs(mixed)<=abs(own)+1e-9),sum(own>=0),sum(page>=0)]
            rows.append([round(float(v),5) if isinstance(v,float) else v for v in row])
            if tag=="Across":
                print(*rows[-1])
    with (grid.ROOT/"meaning/room-scale.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("minimum model part pairs lo page hi low own high lower mixed upper tries above close positive raw".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
