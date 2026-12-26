"""Compare the same fake pages with several limits on changes to word width.

    python tools/room-stretch.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

drift=importlib.import_module("room-drift")
away,step,opt,tilt=drift.away,drift.step,drift.opt,drift.tilt


def pages(data,sets,mode,extra=0):
    sheet={p:s for p,s,*_ in data}
    rng,spare,flips,shape=[np.random.default_rng(s+extra) for s in (373,374,379,383)]
    heights={p:(loc,x,y) for p,loc,x,y in step.pages()}
    boxes=step.eleven.ink.b.boxes(set(heights))
    for p,s,starts,aim,joins,t in data:
        loc,x,y=heights[p]
        source,_=step.eleven.ink.rows(p,boxes[p])
        order=[next(i for i,row in enumerate(source) if row[0]==l) for l in loc]
        h=(y-y.min())/np.ptp(y)-.5
        offset=h[:,None]*(2 if mode=="Slope" else 0)*flips.choice([-1,1],opt.N)
        if mode=="Break":
            offset=drift.positions(mode,2,shape)
        pairs=away.donors(p,"Other sheets",sets,sheet)
        raw=[]
        base=opt.draw(rng,spare,pairs,starts,aim,"Fits","Short",joins,offset[np.argsort(order)],raw=raw)
        yield p,t,x,y,order,list(joins),np.array(raw).transpose(1,0,2),base


def adjust(pages,pct):
    values=[]
    align=[]
    changes=[]
    for p,t,x,y,order,joins,raw,base in pages:
        used,aim,ink,last,gap,first=raw
        frac=np.clip((aim-used)/ink,-pct/100,pct/100)
        e=(used+ink*frac)[order]
        d=[e.std(axis=0,ddof=1),away.near.pile.most(e,1/3),gap.mean(axis=0),
           (last*(1+frac)).mean(axis=0),(first*(1+frac))[joins].mean(axis=0)]
        if pct==2:
            assert np.allclose(base[:5],d)
        values.append(np.column_stack((t,np.array(d))))
        align.append(tilt.ordered(np.vstack((x,e.T)),y))
        changes.append(frac)
    return np.array(values),np.array(align),np.vstack(changes)


def main():
    data=away.sample()
    old=list(grid.read_tsv(grid.ROOT/"meaning/room-drift.tsv"))
    rows=[]
    for name in ("Agreed","All"):
        sets=opt.borrow.supply(name)
        for mode in ("Fixed","Slope","Break"):
            cases=list(pages(data,sets,mode))
            for pct in range(5):
                x,y,f=adjust(cases,pct)
                row=tilt.summary(name,mode,x,y)
                if pct==2:
                    prior=next(r for r in old if r["pool"]==name and r["mode"]==mode and int(r["size"]) in (0,2))
                    assert np.allclose(row[2:],[float(v) for v in list(prior.values())[3:]],atol=.000006)
                total=away.near.combine(x)
                check=np.abs(total[:,1:]-total[:,:1])<=away.tol[:,None]
                passing=np.all(check,axis=0)&np.all(y[:,:,1:].mean(axis=0)>=y[:,:,:1].mean(axis=0),axis=0)
                assert passing.sum()==row[10] and f.shape==(132,500)
                row.insert(2,pct)
                row.extend([*check.sum(axis=1),100*np.abs(f).mean(),
                            100*(f<0).mean(),100*(f>0).mean(),
                            100*(np.abs(f)==pct/100).mean() if pct else 0,
                            100*np.abs(f[:,passing]).mean() if passing.any() else "-"])
                rows.append([round(float(v),5) if isinstance(v,float) else v for v in row])
                print(*rows[-1][:3],*rows[-1][9:14],rows[-1][-1])
    with (grid.ROOT/"meaning/room-stretch.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool mode pct split slope fake slant a b both five seven spread strip gap last first s t g l r avg less more max pass".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
