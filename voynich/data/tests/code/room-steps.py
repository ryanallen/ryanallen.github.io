"""Compare steps between successive ends with reordered ends on the same pages.

    python tools/room-steps.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

blend=importlib.import_module("room-blend")
stretch=blend.stretch


def measure(e):
    d=np.diff(e,axis=1)
    total=((e-e.mean(axis=1,keepdims=True))**2).sum(axis=1)
    assert np.all(total>0)
    return np.stack([abs(d).mean(axis=1),abs(d).max(axis=1),(d*d).sum(axis=1)/total],axis=1)


def ends(cases,pct):
    values=[]
    for p,t,x,y,order,joins,raw,base in cases:
        used,aim,ink,last,gap,first=raw
        frac=np.clip((aim-used)/ink,-pct/100,pct/100)
        e=(used+ink*frac)[order]
        values.append(np.column_stack((x,e)))
    return np.array(values)


def main():
    toy=np.arange(12,dtype=float)
    assert np.all(measure(toy[None,:])<measure(toy[[0,11,1,10,2,9,3,8,4,7,5,6]][None,:]))
    data=stretch.away.sample()
    rows=[]
    for name in ("Agreed","All"):
        sets=stretch.opt.borrow.supply(name)
        rng=np.random.default_rng(390)
        perm=np.random.default_rng(392)
        out={(m,pct):[] for m in blend.modes for pct in (3,4)}
        for trial in range(6):
            pages=[list(stretch.pages(data,sets,m,trial*100)) for m in blend.modes[:3]]
            pick=list(blend.choices(rng))
            idx=perm.permuted(np.broadcast_to(np.arange(12)[None,:,None],(11,12,500)),axis=1)
            for pct in (3,4):
                src=[ends(p,pct) for p in pages]
                for mode,take in zip(blend.modes,pick):
                    e=blend.mix(src,take)
                    known=measure(e).mean(axis=0)
                    fake=measure(np.take_along_axis(e[:,:,1:],idx,axis=1)).mean(axis=0)
                    book=measure(np.take_along_axis(e[:,:,:1],idx,axis=1)).mean(axis=0)
                    out[mode,pct].append((known,fake,book))
        for (mode,pct),samples in out.items():
            known,fake,book=zip(*samples)
            k=np.column_stack([v[:,1:] for v in known])
            f=np.column_stack(fake)
            b=np.column_stack(book)
            for j,kind in enumerate(["Mean","Largest","Relative"]):
                real=known[0][j,0]
                q=np.quantile(k[j],[.025,.5,.975])
                r=[name,mode,pct,kind,real,*q,len(k[j]),(k[j]<=real).sum(),(k[j]>=real).sum(),
                   np.median(b[j]),(b[j]<=real).sum(),np.median(f[j]),(f[j]<=real).sum(),
                   (k[j]<=f[j]).sum()]
                rows.append([round(float(v),6) if isinstance(v,float) else v for v in r])
                if name=="Agreed" and pct==4:
                    print(*rows[-1])
    with (grid.ROOT/"meaning/room-steps.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool mode pct kind book low middle high sets below above shuffle count fake smaller self".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
