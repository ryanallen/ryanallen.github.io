"""Measure how often a known change is detected in repeated widths.

    python tools/room-known-drop.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

same=importlib.import_module("room-same-line")
N=2000
K=999
RULES=[(1,0),(1,.02),(1,.05),(1,.10),(.20,.10),(.10,.20)]


def sample():
    count=0
    for p,lines,width in same.book():
        for group in same.candidates(lines,width):
            keep=[v for v in group if v[1]=="Clear" and not v[4]]
            n=sum(v[0] for v in keep)
            if 0<n<len(keep):
                count+=n
                yield n,np.array([x-offset for end,c,x,offset,large in keep])
    assert count==33


def simulate(groups,rng,n):
    values=np.zeros((n,len(RULES)))
    traded=np.zeros((n,K,len(RULES)))
    for m,arr in groups:
        idx=rng.permuted(np.tile(np.arange(len(arr)),(n,1)),axis=1)
        x=np.broadcast_to(arr[idx][:,:,None],(n,len(arr),len(RULES))).copy()
        toss=rng.random((n,m))
        for j,(chance,drop) in enumerate(RULES):
            x[:,:m,j]+=(toss<chance)*np.log1p(-drop)
        factors=np.r_[np.ones(m),np.full(len(arr)-m,-m/(len(arr)-m))]
        values+=np.einsum("ijk,j->ik",x,factors)
        mix=rng.permuted(np.tile(factors,(n,K,1)),axis=2)
        traded+=np.einsum("ijk,ilj->ilk",x,mix)
    ranks=1+(traded<=values[:,None,:]+1e-10).sum(axis=1)
    return 100*np.expm1(values/33),ranks


def main():
    groups=list(sample())
    rng=np.random.default_rng(456)
    results=[simulate(groups,rng,40) for _ in range(N//40)]
    changes,ranks=[np.concatenate(v) for v in zip(*results)]
    rows=[]
    for (chance,drop),v,r in zip(RULES,changes.T,ranks.T):
        row=[chance,drop,33,N,K,sum(r<=50),np.mean(r<=50),*np.quantile(v,[.025,.5,.975])]
        rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
        print(*rows[-1])
    with (grid.ROOT/"meaning/room-known-drop.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("chance drop ends sets trades caught rate low mid high".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
