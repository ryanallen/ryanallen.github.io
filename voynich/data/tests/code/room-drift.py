"""Does a drifting or stepped margin reproduce the seven measurements?

    python tools/room-drift.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

tilt=importlib.import_module("room-tilt")
away,step,opt=tilt.away,tilt.step,tilt.opt


def positions(mode,size,rng):
    signs=rng.choice([-1,1],(11,opt.N))
    if mode=="Break":
        cuts=rng.integers(3,10,opt.N)
        a=(np.arange(12)[:,None]>=cuts)*signs[0]
    else:
        assert mode=="Drift"
        a=np.vstack((np.zeros(opt.N),signs.cumsum(axis=0)/np.sqrt(11)))
    return size*(a-a.mean(axis=0))


def simulation(data,sets,mode,size):
    sheet={p:s for p,s,*_ in data}
    rng=np.random.default_rng(373)
    spare=np.random.default_rng(374)
    shape=np.random.default_rng(383)
    heights={p:(loc,x,y) for p,loc,x,y in step.pages()}
    boxes=step.eleven.ink.b.boxes(set(heights))
    values=[]
    align=[]
    for p,s,starts,aim,joins,t in data:
        loc,x,y=heights[p]
        source,_=step.eleven.ink.rows(p,boxes[p])
        order=[next(i for i,row in enumerate(source) if row[0]==l) for l in loc]
        offset=positions(mode,size,shape)[np.argsort(order)]
        assert np.allclose(offset.mean(axis=0),0)
        pairs=away.donors(p,"Other sheets",sets,sheet)
        ends=[]
        d=opt.draw(rng,spare,pairs,starts,aim,"Fits","Short",joins,offset,ends)
        e=np.array(ends)[order]
        assert np.allclose(e.std(axis=0,ddof=1),d[0])
        assert np.array_equal(away.near.pile.most(e,1/3),d[1])
        values.append(np.column_stack((t,np.array(d[:5]))))
        align.append(tilt.ordered(np.vstack((x,e.T)),y))
    return np.array(values),np.array(align)


def main():
    data=away.sample()
    old=list(grid.read_tsv(grid.ROOT/"meaning/room-tilt.tsv"))
    rows=[]
    for name in ("Agreed","All"):
        sets=opt.borrow.supply(name)
        for mode in ("Slope","Break","Drift"):
            for size in range(4):
                x,y=(tilt.simulation(data,sets,size) if mode=="Slope" else simulation(data,sets,mode,size))
                row=tilt.summary(name,size,x,y)
                row=[round(float(v),5) if isinstance(v,float) else v for v in row]
                if not size or mode=="Slope":
                    known=next(r for r in old if r["pool"]==name and int(r["tilt"])==size)
                    assert list(map(float,row[2:]))==[float(v) for v in list(known.values())[2:]]
                if not size and mode!="Slope":
                    continue
                row.insert(1,mode if size else "Fixed")
                rows.append(row)
                print(*row)
    with (grid.ROOT/"meaning/room-drift.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool mode size split slope fake slant a b both five seven spread strip gap last first".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
