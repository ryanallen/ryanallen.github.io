"""Compare steps across short and long separations on the same pages.

    python tools/room-skips.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

steps=importlib.import_module("room-steps")
stretch=steps.stretch
blend=steps.blend


def masks(data):
    locs={p:(l,y) for p,l,x,y in stretch.step.pages()}
    nums=[]
    gaps=[]
    for p,*_ in data:
        l,y=locs[p]
        nums.append(np.diff([int(v.split(".")[1]) for v in l])==1)
        d=np.diff(y)
        gaps.append(d<=np.median(d))
    return {"Numbers":np.array(nums),"Height":np.array(gaps)}


def measures(e,mask):
    d=abs(np.diff(e,axis=1))
    assert d.shape[:2]==mask.shape
    left=d[mask].mean(axis=0)
    right=d[~mask].mean(axis=0)
    total=(mask.sum()*left+(~mask).sum()*right)/mask.size
    assert np.allclose(total,steps.measure(e)[:,0].mean(axis=0))
    diffs=np.array([v[~m].mean(axis=0)-v[m].mean(axis=0) for v,m in zip(d,mask) if m.any() and not m.all()])
    return np.array([left,right,right-left,diffs.mean(axis=0),(diffs>0).sum(axis=0),total])


def main():
    data=stretch.away.sample()
    classes=masks(data)
    old=list(grid.read_tsv(grid.ROOT/"meaning/room-steps.tsv"))
    rows=[]
    for name in ("Agreed","All"):
        sets=stretch.opt.borrow.supply(name)
        rng=np.random.default_rng(390)
        out={(m,pct,k):[] for m in blend.modes[:4] for pct in (3,4) for k in classes}
        for trial in range(6):
            pages=[list(stretch.pages(data,sets,m,trial*100)) for m in blend.modes[:3]]
            pick=list(blend.choices(rng))
            for pct in (3,4):
                src=[steps.ends(p,pct) for p in pages]
                for mode,take in zip(blend.modes[:4],pick):
                    e=blend.mix(src,take)
                    for k,mask in classes.items():
                        out[mode,pct,k].append(measures(e,mask))
        for (mode,pct,k),samples in out.items():
            prior=next(r for r in old if (r["pool"],r["mode"],int(r["pct"]),r["kind"])==(name,mode,pct,"Mean"))
            raw=np.column_stack([samples[0][:,0],*[s[:,1:] for s in samples]])
            assert np.isclose(np.median(raw[5,1:]),float(prior["middle"]),atol=.000001)
            assert np.isclose(raw[5,0],float(prior["book"]),atol=.000001)
            m=classes[k]
            both=(m.any(axis=1)&(~m).any(axis=1)).sum()
            for j,kind in enumerate(["Short","Long","Difference","Per page","Long larger"]):
                b=raw[j,0]
                v=raw[j,1:]
                row=[name,mode,pct,k,m.sum(),(~m).sum(),both,kind,b,
                     *np.quantile(v,[.025,.5,.975]),len(v),(v<=b+1e-9).sum(),(v>=b-1e-9).sum()]
                rows.append([round(float(q),6) if isinstance(q,float) else q for q in row])
                if mode=="Equal" and name=="Agreed":
                    print(*rows[-1])
    with (grid.ROOT/"meaning/room-skips.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool mode pct by short long pages kind book low middle high sets below above".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
