"""Check how strongly particular pages influence the last word result.

    python tools/room-leave.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

links=importlib.import_module("room-links")


def ranks(v):
    _,idx,n=np.unique(v,return_inverse=True,return_counts=True)
    return (np.cumsum(n)-(n-1)/2)[idx]


def scores(rows,rng,rank):
    each=[]
    cov=[]
    for a in rows:
        if rank:
            a=np.array([ranks(v) for v in a])
        v=a-a.mean(axis=1,keepdims=True)
        ix=rng.permuted(np.tile(np.arange(a.shape[1]),(3000,1)),axis=1)
        ids=np.vstack([np.arange(a.shape[1]),ix])
        numerator=(v[0]*v[1:,ids]).sum(axis=2)
        squares=(v*v).sum(axis=1)
        cov.append((numerator,squares))
        denom=np.sqrt(squares[0]*squares[1:])
        each.append(np.divide(numerator,denom[:,None],out=np.full_like(numerator,np.nan),
                              where=denom[:,None]>0))
    s=sum(v[1] for v in cov)
    d=np.sqrt(s[0]*s[1:])[:,None]
    corr=np.divide(sum(v[0] for v in cov),d,out=np.full_like(cov[0][0],np.nan),where=d>0)
    return corr,np.array(each)


def main():
    data=links.stretch.away.sample()
    keys=[p for p,*_ in data]
    loc={p:(l,x) for p,l,x,y in links.stretch.step.pages()}
    out=[]
    for name in ("All","Agreed"):
        take,values=links.select(data,name=="Agreed")
        rows={}
        ids={}
        for i,p in enumerate(keys):
            which=take[i]
            rows[p]=np.vstack([loc[p][1],values[i,1,:,0],values[i,3,:,0]])[:,which]
            ids[p]=np.array(loc[p][0])[which]
        samples=[("Together",rows),("No long word",{p:v[:,ids[p]!="f107r.24"] for p,v in rows.items()}),
                 ("No pool or hole",{p:v for p,v in rows.items() if p not in ("f84r","f116r")})]
        samples.extend(("Omit "+p,{q:v for q,v in rows.items() if q!=p}) for p in keys)
        samples.extend((p,{p:rows[p]}) for p in keys)
        for label,subset in samples:
            for scale in ("Measured","Rank"):
                rng=np.random.default_rng(397)
                both,each=scores(list(subset.values()),rng,scale=="Rank")
                for j,item in enumerate(("Word","Space")):
                    v=both[j]
                    a=each[:,j]
                    ok=a[np.isfinite(a[:,0])]
                    row=[name,label,scale,item,len(subset),sum(t.shape[1] for t in subset.values()),len(ok)]
                    if not len(ok):
                        row+=["-"]*7
                    else:
                        mean=ok.mean(axis=0)
                        row.extend([v[0],sum(v[1:]<=v[0]+1e-10),sum(v[1:]>=v[0]-1e-10),
                                    sum(ok[:,0]<-1e-10),mean[0],sum(mean[1:]<=mean[0]+1e-10),3000])
                    out.append([round(float(x),6) if isinstance(x,float) else x for x in row])
                    if label in ("Together","No long word","No pool or hole"):
                        print(*out[-1])
    with (grid.ROOT/"meaning/room-leave.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group sample scale item pages lines valid score low high negative mean below tries".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
