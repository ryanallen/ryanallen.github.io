"""Do wider last words go with line ends farther to the right?

    python tools/room-links.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

blend=importlib.import_module("room-blend")
stretch=blend.stretch
copies=importlib.import_module("room-copies")


def select(data,agreed):
    rows={l:v for p,l,b,f,v in copies.sample() if not agreed or f["Both ways"]}
    loc={p:l for p,l,x,y in stretch.step.pages()}
    take=np.array([[l in rows for l in loc[p]] for p,*_ in data])
    assert take.sum()==(51 if agreed else 130)
    values=np.array([[rows.get(l,[0]*4) for l in loc[p]] for p,*_ in data])
    return take,values.transpose(0,2,1)[:,:,:,None]


def fake(cases,pct):
    out=[]
    for p,t,x,y,order,joins,raw,base in cases:
        used,aim,ink,last,gap,first=raw
        frac=np.clip((aim-used)/ink,-pct/100,pct/100)
        width=last*(1+frac)
        e=(used+ink*frac)[order]
        out.append(np.array([e,width[order],gap[order]]))
    return np.array(out)


def corr(a,mask):
    m=mask[:,None,:,None]
    center=(a*m).sum(axis=2,keepdims=True)/m.sum(axis=2,keepdims=True)
    v=(a-center)*m
    n=v/np.sqrt((v*v).sum(axis=(0,2),keepdims=True))
    return (n[:,:1]*n[:,1:]).sum(axis=(0,2))


def shuffle(a,mask,rng):
    joined=np.repeat(a,3001,axis=-1)
    for i,m in enumerate(mask):
        which=np.flatnonzero(m)
        idx=rng.permuted(np.tile(which,(3000,1)),axis=1)
        for k in range(1,joined.shape[1]):
            joined[i,k,which,1:]=a[i,k,idx,0].T
    return corr(joined,mask)


def main():
    data=stretch.away.sample()
    loc={p:x for p,l,x,y in stretch.step.pages()}
    end=np.array([loc[p] for p,*_ in data])[:,None,:,None]
    rows=[]
    masks={}
    kinds=["Last word","Last space","Earlier word","Earlier space"]
    rng=np.random.default_rng(395)
    for name in ("All","Agreed"):
        mask,raw=select(data,name=="Agreed")
        assert np.all(mask.sum(axis=1))
        metrics=shuffle(np.concatenate([end,raw[:,[1,3,0,2]]],axis=1),mask,rng)
        masks[name]=(mask,metrics)
        for j,v in enumerate(metrics):
            rows.append([name,mask.sum(),kinds[j],"Mixed","Same lines","-",v[0],*np.quantile(v[1:],[.025,.5,.975]),
                         3000,(v[1:]<=v[0]).sum(),(v[1:]>=v[0]).sum(),(v[1:501]<=v[0]).sum()])
            print(*rows[-1])
    for pool in ("Agreed","All"):
        sets=stretch.opt.borrow.supply(pool)
        rng=np.random.default_rng(390)
        out={(name,m,pct):[] for name in masks for m in blend.modes[:4] for pct in (3,4)}
        for trial in range(6):
            pages=[list(stretch.pages(data,sets,m,trial*100)) for m in blend.modes[:3]]
            pick=list(blend.choices(rng))
            for pct in (3,4):
                src=[fake(p,pct) for p in pages]
                for mode,take in zip(blend.modes[:4],pick):
                    a=src[0].copy()
                    for i in (1,2):
                        np.copyto(a,src[i],where=(take==i)[:,None,None,:])
                    for name,(mask,metrics) in masks.items():
                        out[name,mode,pct].append(corr(a,mask))
        for (name,mode,pct),values in out.items():
            mask,metrics=masks[name]
            for j,v in enumerate(np.column_stack(values)):
                b=metrics[j,0]
                assert len(v)==3000 and np.isfinite(v).all()
                rows.append([name,mask.sum(),kinds[j],pool,mode,pct,b,*np.quantile(v,[.025,.5,.975]),
                             len(v),(v<=b).sum(),(v>=b).sum(),(v[:500]<=b).sum()])
                if mode=="Equal" and pool=="Agreed":
                    print(*rows[-1])
    with (grid.ROOT/"meaning/room-links.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rows n what pool mode pct real low middle high tries below above first".split())
        for r in rows:
            w.writerow([round(float(v),6) if isinstance(v,float) else v for v in r])
    print(len(rows))


if __name__=="__main__":
    main()
