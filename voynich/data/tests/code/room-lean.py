"""How much of the sideways movement goes away if the lines are level?

    python tools/room-lean.py sources/corpora
"""
import grid
import csv
import importlib
import numpy as np

step=importlib.import_module("room-step")


def measure(v):
    x,y=np.array(v).T
    return (x-x.mean())@(y-y.mean())/np.sum((x-x.mean())**2)


def slopes(lines):
    usable=[v for v in lines if len(v)>=4]
    return len(usable),np.median([measure(v[1:-1]) for v in usable]),np.median([measure(v) for v in lines])


def correct(x,y,b):
    return (x+b*(y-y.mean()))/np.sqrt(1+b*b)


def pages():
    src=list(step.pages())
    boxes=step.eleven.ink.b.boxes({p for p,*_ in src})
    for p,loc,x,y in src:
        d=boxes[p]
        _,u=step.eleven.ink.rows(p,d)
        lines=[sorted([((l+r)/2,h) for (k,j),(word,l,r,h) in d.items() if k==key]) for key in loc]
        yield p,loc,x,y/u,lines


def controls():
    rng=np.random.default_rng(380)
    h=np.arange(12)*2.5
    for change in (0,3):
        for slope in (-.05,.05):
            row=rng.normal(0,.25,12)+change*(h>14)
            x=row-slope*h
            y=h+slope*row
            lines=[[(a-slope*k,k+slope*a) for a in range(-50,0,5)] for k in h]
            assert np.isclose(slopes(lines)[1],slope)
            assert np.allclose(np.diff(correct(x,y,slope)),np.diff(row)*np.sqrt(1+slope*slope))
            yield f"Drawn {change}",list(range(12)),x,y,lines


def main():
    rng=np.random.default_rng(380)
    rows=[]
    sums={}
    for p,l,x,y,lines in [*pages(),*controls()]:
        n,inside,whole=slopes(lines)
        assert n>=6
        index=rng.permuted(np.tile(np.arange(12),(20000,1)),axis=1)
        for mode,b in [("None",0),("Middle",inside),("All",whole),("Reverse",-inside)]:
            z=correct(x,y,b)
            corr,f,d=step.score(np.vstack([z,z[index]]),y)
            best=f.max(axis=1)
            if not p.startswith("Drawn"):
                sums.setdefault(mode,[]).append([best,corr])
            after={"f84r":"f84r.24","f116r":"f116r.8"}.get(p)
            j=l.index(after)-2 if after else 3 if p.startswith("Drawn") else f[0].argmax()
            row=[p,mode,n,b,b*np.ptp(y),l[j+2],d[0,j],z.std(ddof=1),best[0],step.check(best),corr[0],step.check(corr)]
            rows.append(row)
    for mode,v in sums.items():
        best,corr=np.mean(v,axis=0)
        rows.append(["Together",mode]+["-"]*6+[best[0],step.check(best),corr[0],step.check(corr)])
    with (grid.ROOT/"meaning/room-lean.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page mode n slope shift after jump spread best count tilt ashigh".split())
        for row in rows:
            r=[round(float(v),5) if isinstance(v,float) else v for v in row]
            if row[0] in ("f84r","f116r","Together"):
                print(*r)
            w.writerow(r)
    print(len(rows))


if __name__=="__main__":
    main()
