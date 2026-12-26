"""Compare sizes on the same lines and at different distances with equal weights.

    python tools/room-distance.py sources/corpora
"""
from collections import defaultdict
from itertools import combinations
import csv
import grid
import importlib
import numpy as np

raw=importlib.import_module("room-unscaled")
N=2000


def sides(data,rng):
    groups=defaultdict(list)
    values=[]
    locs=[]
    for i,(l,row) in enumerate(data):
        for w,x,a,b in row:
            groups[w].append(len(values))
            values.append(x)
            locs.append((i,a,b))
    locs=np.array(locs)
    v=np.tile(values,(N+1,1))
    ok=np.zeros(len(values),dtype=bool)
    for ids in groups.values():
        if len(set(locs[ids,0]))>1:
            ok[ids]=True
            v[:,ids]-=v[0,ids].mean()
            v[1:,ids]=rng.permuted(v[1:,ids],axis=1)
    for j,kind in enumerate(["Alternating","Halves"],1):
        numbers=[]
        parts=[]
        for i,(l,row) in enumerate(data):
            keep=ok&(locs[:,0]==i)
            ix=[np.flatnonzero(keep&(locs[:,j]==side)) for side in (0,1)]
            if min(map(len,ix))>=2:
                numbers.append(int(l.split(".")[1]))
                parts.append([v[:,g].mean(axis=1) for g in ix])
        if len(parts)<2:
            continue
        a,b=np.array(parts).transpose(1,0,2)
        nums=np.array(numbers)
        shift=.05*(nums-nums.mean())[:,None]/np.ptp(nums)
        common=rng.normal(0,.05,(len(a),N))
        def extend(x):
            y=np.column_stack((x,x[:,1:]+shift,x[:,1:]+common))
            return y-y.mean(axis=0)
        yield kind,nums,extend(a),extend(b)


def main():
    rng=np.random.default_rng(412)
    totals=defaultdict(lambda:np.zeros((4,3*N+1)))
    counts=defaultdict(int)
    for src,p,rows in raw.source():
        for kind,nums,a,b in sides(raw.convert(rows,"Original"),rng):
            for i,j in combinations(range(len(nums)),2):
                distance=abs(nums[i]-nums[j])
                gap="Next" if distance==1 else "Two to five" if distance<=5 else "Six or more"
                s=np.array([a[i]*b[i]+a[j]*b[j],a[i]*b[j]+a[j]*b[i],
                            a[i]**2+a[j]**2,b[i]**2+b[j]**2])
                assert np.allclose(s[0]-s[1],(a[i]-a[j])*(b[i]-b[j]))
                for name in (src,"Both"):
                    key=name,kind,gap
                    totals[key]+=s
                    counts[key]+=1
    out=[]
    for key,(inside,cross,x,y) in sorted(totals.items()):
        prod=np.sqrt(x*y)
        assert np.all(prod>0)
        same,away=inside/prod,cross/prod
        diff=same-away
        r=[*key,counts[key],same[0],away[0],diff[0],N]
        for z in np.split(diff[1:],3):
            r.extend([*np.quantile(z,[.025,.5,.975]),sum(z>=diff[0]-1e-10)])
        out.append([round(float(v),6) if isinstance(v,float) else v for v in r])
        if key[0]=="Both":
            print(*out[-1])
    with (grid.ROOT/"meaning/room-distance.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pages split gap count same across diff tries a mix b high c slow d more e shared f above".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
