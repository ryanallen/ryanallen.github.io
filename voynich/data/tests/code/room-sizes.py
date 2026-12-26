"""Write nonsense using widths and internal gaps measured on the same page.

    python tools/room-sizes.py sources/corpora
"""
import csv
from collections import defaultdict
import grid
import importlib
import numpy as np

ink=importlib.import_module("room-ink")
N=500


def sample():
    pages={r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/room-steady.tsv") if r["phase"]=="Voynich"}
    single={r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/room-fill.tsv")
            if r["method"]=="Selected boxes" and r["page"]!="Together"}
    assert len(pages)==45 and len(single)==31 and single<=pages
    data=ink.b.boxes(pages)
    for p in sorted(pages):
        ends,unit=ink.rows(p,data[p])
        words,gaps,starts,bad=[],[],[],[]
        for line,x,y in ends:
            row={j:b for (k,j),b in data[p].items() if k==line}
            last=max(row)
            assert row[last][2]==x
            mid=[row[j][1]+row[j][2] for j in sorted(row)]
            if any(u>=v for u,v in zip(mid,mid[1:])):
                bad.append(line)
            starts.append(row[1][1] if 1 in row else None)
            for j,(_,a,b,_) in row.items():
                if 1<j<last:
                    words.append(b-a)
                    if j>2 and j-1 in row:
                        gaps.append(a-row[j-1][2])
        yield p,p in single,unit,bad,starts,words,gaps,[x for l,x,y in ends]


def write(rng,unit,starts,widths,gaps,cap):
    pending=rng.choice(widths,N)
    carry,extra=[],[]
    assert cap-max(starts)>max(widths)
    for start in starts:
        pos=start+pending
        moving=np.ones(N,dtype=bool)
        pending=np.zeros(N)
        gap=np.zeros(N)
        while moving.any():
            ix=np.flatnonzero(moving)
            trial=rng.choice(widths,len(ix))
            spaces=rng.choice(gaps,len(ix))
            end=pos[ix]+trial+spaces
            fit=end<=cap
            pos[ix[fit]]=end[fit]
            pending[ix[~fit]]=trial[~fit]
            gap[ix[~fit]]=spaces[~fit]
            moving[ix[~fit]]=False
        assert np.all(pos+pending+gap>cap) and np.all(pos<=cap)
        choices=pos[:,None]+gap[:,None]+rng.choice(widths,(N,4))
        plus=np.where(choices<=cap,choices,pos[:,None]).max(axis=1)
        assert np.all(plus>=pos) and np.all(plus<=cap)
        carry.append(pos)
        extra.append(plus)
    return [np.std(v,axis=0,ddof=1)/unit for v in (carry,extra)]


def main():
    rng=np.random.default_rng(353)
    cut=2.45
    rows=[]
    studies=defaultdict(list)
    for p,selected,unit,bad,starts,words,gaps,ends in sample():
        median=float(np.median([x for x in starts if x is not None]))
        before=starts.count(None)
        keep=[x for x in gaps if x>=0]
        real=np.std(ends,ddof=1)/unit
        info=[p,"Yes" if selected else "No",len(words),len(gaps),sum(g>0 for g in gaps),
              len(gaps)-len(keep),before," ".join(bad) or "-",round(real,5)]
        if bad:
            print("Skip",p,bad)
            rows.append(info+["-"]*9)
            assert not selected
            continue
        for offset in [0,1]:
            for gmode,spaces in [("Middle",[np.median(keep)]),("Sample",keep)]:
                for left,begins in [("Fixed",[median]*12),("Measured",[median if s is None else s for s in starts])]:
                    models=write(rng,unit,begins,words,spaces,max(ends)+offset*unit)
                    for mode,spread in zip(["Carry","One more"],models):
                        key=offset,gmode,left,mode
                        studies[key].append((selected,real,spread))
                        rows.append(info+list(key)+[N,int((spread<=cut).sum()),round(float(np.median(spread)),5),
                                                    int((spread<=real).sum()),"-"])
    summaries=[]
    for key,results in studies.items():
        for name in ["Apply cutoff","Same scans"]:
            use=[(v,mix) for selected,v,mix in results if name=="Apply cutoff" or selected]
            obs=np.array([v for v,mix in use])
            arr=np.array([mix for v,mix in use])
            passing=arr<=cut
            if name=="Apply cutoff":
                obs=obs[obs<=cut]
                arr=np.where(passing,arr,np.nan)
            assert np.all(passing.sum(axis=0)>0)
            actual=float(np.median(obs))
            med=np.nanmedian(arr,axis=0)
            hit=int((med<=actual).sum())
            summaries.append([name,len(use),"-","-","-","-","-","-",round(actual,5),*key,N,
                              float(np.median(passing.sum(axis=0))),round(float(np.median(med)),5),hit,len(obs)])
            if key[:3]==(0,"Sample","Measured"):
                print(name,len(use),key,*summaries[-1][14:])
    with (grid.ROOT/"meaning/room-sizes.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page selected words gaps positive overlap missing skip observed offset gap start rule tries passing median aslow used".split())
        w.writerows(summaries+rows)
    print(len(rows)+len(summaries))


if __name__=="__main__":
    main()
