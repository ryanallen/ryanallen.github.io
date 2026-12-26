"""Would too many of the twelve lines end in one small spot?

    python tools/room-pile.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

share=importlib.import_module("room-share")


def most(values,width):
    y=np.sort(values,axis=0)
    best=np.ones(y.shape[1],dtype=int)
    for k in range(1,len(y)):
        best+=np.any(y[k:]-y[:-k]<=width+1e-10,axis=0)
    return best


def models():
    rng=np.random.default_rng(354)
    noise=np.random.default_rng(355)
    sheet={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    rows=[r for r in grid.read_tsv(grid.ROOT/"meaning/room-share.tsv") if r["chosen"]=="Yes"]
    limits={r["method"]:float(r["limit"]) for r in rows if r["set"]=="Choose"}
    groups={s:r["set"] for r in rows for s in r["sheets"].split()}
    assert len(limits)==3 and len(groups)==11
    for p,selected,unit,bad,starts,words,gaps,ends in share.sizes.sample():
        if not selected:
            continue
        assert not bad
        left=np.median([x for x in starts if x is not None])
        starts=np.array([left if x is None else x for x in starts])
        draw=share.blank_lines(rng,unit,starts,words,[g for g in gaps if g>=0],ends)
        room,ink,n,_,_=draw
        jitter=noise.uniform(-1,1,room.shape)
        yield p,groups[sheet[p]],"Boxes",0,(max(ends)-np.array(ends)[:,None])/unit
        for rule,amount in [("Carry",0),("Last gap",limits["Last gap"]*(n>0)),
                            ("Every gap",limits["Every gap"]*n),("Word widths",limits["Word widths"]*ink)]:
            rest=np.maximum(room-amount,0)
            if rule!="Carry":
                assert np.allclose(rest.std(axis=0,ddof=1),share.change(draw,rule,limits[rule])[0])
            for error in [0,1/6,1/2]:
                yield p,groups[sheet[p]],rule,error,rest+error*jitter


def main():
    assert most(np.array([[0,1,1,2],[2,1,0,2]]).T,1).tolist()==[3,3]
    groups=defaultdict(list)
    details=[]
    for p,part,method,err,d in models():
        spread=np.std(d,axis=0,ddof=1)
        for strip in [0,1/3,2/3]:
            count=most(d,strip)
            groups[part,method,err,strip].append((count,spread))
            if method=="Boxes":
                details.append([p,part,method,0,strip,1,count[0],spread[0],"-","-","-"])
    rows=[]
    median=lambda key:np.median(np.array(groups[key]),axis=0)
    for key,v in groups.items():
        part,method,err,strip=key
        count,spread=median(key)
        c,s=median((part,"Boxes",0,strip))
        yes=(count<=c[0]) & (spread<=s[0])
        row=["Together",part,method,err,strip,len(v),np.median(count),np.median(spread)]
        row.extend(["-"]*3 if method=="Boxes" else [int((count<=c[0]).sum()),int((spread<=s[0]).sum()),int(yes.sum())])
        rows.append(row)
        if part=="Check" and (strip==1/3 or (method=="Boxes" and not strip)):
            print(*[round(float(x),5) if isinstance(x,float) else x for x in row])
    with (grid.ROOT/"meaning/room-pile.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page group rule error strip pages ends spread few tight both".split())
        for row in rows+details:
            w.writerow([round(float(x),5) if isinstance(x,float) else x for x in row])
    print(len(rows)+len(details))


if __name__=="__main__":
    main()
