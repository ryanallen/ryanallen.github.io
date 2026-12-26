"""Fit a small change in spacing on some sheets and test it on the rest.

    python tools/room-share.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

sizes=importlib.import_module("room-sizes")
N=500
rules={"Last gap":np.arange(33)/4,"Every gap":np.arange(21)/20,"Word widths":np.arange(21)/100}


def blank_lines(rng,unit,starts,words,spaces,ends):
    cap=max(ends)
    pending=rng.choice(words,N)
    lines=[]
    for x in starts:
        pen=x+pending
        width=pending.copy()
        last=np.zeros(N)
        count=np.zeros(N)
        moving=np.ones(N,dtype=bool)
        while moving.any():
            ix=np.flatnonzero(moving)
            trial=rng.choice(words,len(ix))
            gaps=rng.choice(spaces,len(ix))
            stop=pen[ix]+gaps+trial
            fit=stop<=cap
            done=ix[~fit]
            moving[done]=False
            pending[done]=trial[~fit]
            use=ix[fit]
            last[use]=gaps[fit]
            pen[use]=stop[fit]
            count[use]+=1
            width[use]+=trial[fit]
        assert np.all(pen<=cap) and np.all(width<=pen-x)
        lines.append([(cap-pen)/unit,width/unit,count,last/unit,(pen-x-width)/unit])
    return np.array(lines).transpose(1,0,2)


def change(draw,method,limit):
    room,ink,count,last,total=draw
    if method=="Last gap":
        take=np.minimum(room,limit)*(count>0)
        total,last=total+take,last+take
    elif method=="Every gap":
        take=np.minimum(room,limit*count)
        total,last=total+take,last+take/np.maximum(1,count)
    else:
        assert method=="Word widths"
        take=np.minimum(room,limit*ink)
    assert np.all((take>=0)&(take<=room))
    spread=np.std(room-take,axis=0,ddof=1)
    final=last[count>0].mean()
    other=(total-last).sum()/np.maximum(count-1,0).sum()
    return spread,final,other,take.mean(),(room==take).mean()


def measured(p,boxes,unit):
    data=boxes[p]
    lines,_=sizes.ink.rows(p,data)
    last,others=[],[]
    for line,x,y in lines:
        row={j:b for (k,j),b in data.items() if k==line}
        for j,b in row.items():
            if j-1 not in row:
                continue
            gap=(b[1]-row[j-1][2])/unit
            if gap>=0:
                (last if j==max(row) else others).append(gap)
    assert last and others
    return np.mean(last),np.mean(others),len(last),len(others)


def main():
    rng=np.random.default_rng(354)
    keys={r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/room-sizes.tsv") if r["selected"]=="Yes"}
    sheet={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    assert len(keys)==31 and keys<=set(sheet)
    first=set(sorted({sheet[p] for p in keys})[::2])
    coord=sizes.ink.b.boxes(keys)
    groups={"Choose":[],"Check":[]}
    for p,selected,unit,bad,starts,words,gaps,ends in sizes.sample():
        if not selected:
            continue
        assert not bad
        left=np.median([x for x in starts if x is not None])
        starts=np.array([left if x is None else x for x in starts])
        draw=blank_lines(rng,unit,starts,words,[g for g in gaps if g>=0],ends)
        actual=np.std(ends,ddof=1)/unit
        a,b,na,nb=measured(p,coord,unit)
        groups["Choose" if sheet[p] in first else "Check"].append((p,draw,actual,a,b,na,nb))
    rows=[]
    for method,limits in rules.items():
        for label,group in groups.items():
            real,final,other,na,nb=zip(*(item[2:] for item in group))
            target=np.median(real)
            results=[]
            for limit in limits:
                samples=[change(d,method,limit) for _,d,*rest in group]
                med=np.median([x[0] for x in samples],axis=0)
                values=np.mean([x[1:] for x in samples],axis=0)
                results.append([method,label,float(limit),len(group),target,np.median(med),
                                int((med<=target).sum()),np.mean(final),values[0],np.mean(other),
                                values[1],values[2],values[3],sum(na),sum(nb)])
            if label=="Choose":
                use=min(results,key=lambda r:abs(r[5]-target))[2]
            for row in results:
                if label=="Check" and row[2] not in (0,use):
                    continue
                picked=row[2]==use
                row=[round(float(x),5) if isinstance(x,(float,np.floating)) else x for x in row]
                rows.append(row+["Yes" if picked else "No"," ".join(sorted({sheet[t[0]] for t in group}))])
                if picked or row[2]==0:
                    print(*rows[-1])
    with (grid.ROOT/"meaning/room-share.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("method set limit pages real made tight last fake earlier before add hits ends inside chosen sheets".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
