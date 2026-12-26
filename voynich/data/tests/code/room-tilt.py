"""Can a sloping margin reproduce both the order and the earlier scores?

    python tools/room-tilt.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

away=importlib.import_module("room-away")
step=importlib.import_module("room-step")
opt=away.option


def ordered(x,y):
    slope,f,_=step.score(x,y)
    return np.array([f.max(axis=1),slope])


def simulation(data,sets,tilt,seed=373):
    sheet={p:s for p,s,*_ in data}
    rng=np.random.default_rng(seed)
    spare=np.random.default_rng(seed+1)
    flips=np.random.default_rng(seed+6)
    heights={p:(loc,x,y) for p,loc,x,y in step.pages()}
    boxes=step.eleven.ink.b.boxes(set(heights))
    values=[]
    align=[]
    for p,s,starts,aim,joins,t in data:
        loc,x,y=heights[p]
        source,_=step.eleven.ink.rows(p,boxes[p])
        order=[next(i for i,row in enumerate(source) if row[0]==l) for l in loc]
        h=(y-y.min())/np.ptp(y)-.5
        offset=h[np.argsort(order),None]*tilt*flips.choice([-1,1],opt.N)
        pairs=away.donors(p,"Other sheets",sets,sheet)
        ends=[]
        d=opt.draw(rng,spare,pairs,starts,aim,"Fits","Short",joins,offset,ends)
        e=np.array(ends)[order]
        assert np.allclose(e.std(axis=0,ddof=1),d[0])
        assert np.array_equal(away.near.pile.most(e,1/3),d[1])
        values.append(np.column_stack((t,np.array(d[:5]))))
        align.append(ordered(np.vstack((x,e.T)),y))
    return np.array(values),np.array(align)


def summary(name,label,values,align):
    result=away.near.combine(values)
    good=np.all(abs(result[:,1:]-result[:,:1])<=away.tol[:,None],axis=0)
    actual=align.mean(axis=0)
    high=actual[:,1:]>=actual[:,:1]
    both=high.all(axis=0)
    return [name,label,*actual[:,0],*np.median(actual[:,1:],axis=1),*high.sum(axis=1),
            both.sum(),good.sum(),(good&both).sum(),*np.median(result[:,1:],axis=1)]


def main():
    data=away.sample()
    rows=[]
    for name in ("Agreed","All"):
        sets=opt.borrow.supply(name)
        for tilt in (0,1,2,3):
            x,y=simulation(data,sets,tilt)
            row=summary(name,tilt,x,y)
            if tilt==0:
                assert row[9]==(265 if name=="Agreed" else 35)
            rows.append([round(float(v),5) if isinstance(v,float) else v for v in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/room-tilt.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool tilt split slope fake slant a b both five seven spread strip gap last first".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
