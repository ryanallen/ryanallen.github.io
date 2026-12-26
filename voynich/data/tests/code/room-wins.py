"""How often is the lower of two matching words wider?

    python tools/room-wins.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

down=importlib.import_module("room-down")
N=2000


def page(groups,rng,omit,spacing):
    lo,hi=np.quantile([r[1] for g in groups.values() for r in g],[.1,.9])
    if lo>=hi:
        return
    count=np.zeros((2,N+1),int)
    wins=np.zeros((2,N+1))
    xy=np.zeros((2,N+1))
    xx=np.zeros(2)
    for word,g in groups.items():
        if omit=="Short letters" and set(word)&set("ktpf"):
            continue
        if omit!="All":
            g=[r for r in g if np.exp(r[3])<2*spacing-1e-8]
            if len({r[0] for r in g})<2:
                continue
        y,w,h=np.array([row[1:] for row in g]).T
        z=(y-y.mean())/(hi-lo)
        ids=np.tile(np.arange(len(g)),(N+1,1))
        ids[1:]=rng.permuted(ids[1:],axis=1)
        widths=w[ids]
        clean=max(np.ptp(w),np.ptp(h))<=np.log(1.5)+1e-9
        for i in range(1+int(clean)):
            xy[i]+=widths@z
            xx[i]+=z@z
        left=np.flatnonzero(y<(lo+hi)/2)
        right=np.flatnonzero(y>=(lo+hi)/2)
        if min(len(left),len(right))==0:
            continue
        a,b=np.repeat(right,len(left)),np.tile(left,len(right))
        dw=widths[:,a]-widths[:,b]
        dh=h[ids[:,a]]-h[ids[:,b]]
        points=(dw>0)+.5*(dw==0)
        wins[0]+=points.mean(axis=1)
        count[0]+=1
        keep=np.maximum(abs(dw),abs(dh))<=np.log(1.5)+1e-9
        n=keep.sum(axis=1)
        wins[1]+=(points*keep).sum(axis=1)/np.maximum(1,n)
        count[1]+=n>0
    for i,group in enumerate(("All","Within 1.5")):
        if xx[i]>1e-9:
            yield omit+", "+group,"Slope",xy[i]/xx[i]
        yield omit+", "+group,"Wins",np.divide(wins[i],count[i],out=np.full(N+1,np.nan),where=count[i]>0)


def mean(x):
    a=np.array(x)
    n=np.isfinite(a).sum(axis=0)
    return np.divide(np.nansum(a,axis=0),n,out=np.full(N+1,np.nan),where=n>0)


def main():
    rng=np.random.default_rng(419)
    rng2=np.random.default_rng(1419)
    data=defaultdict(lambda:defaultdict(list))
    for p,s,hand,old,(groups,centers) in down.source(True):
        words=sum(map(len,groups.values()))
        lines=len({r[0] for g in groups.values() for r in g})
        if words<10 or lines<6:
            continue
        names=["First"] if old else ["Others, loose"]
        if not old and words>=20 and lines>=12:
            names.append("Others")
        mid={int(l.split(".")[-1]):np.median(v) for l,v in centers.items() if l.split(".")[-1].isdigit()}
        gaps=[abs(y-mid[i+1]) for i,y in mid.items() if i+1 in mid]
        if not gaps:
            gaps=list(abs(np.diff([mid[k] for k in sorted(mid)])))
        assert gaps and np.median(gaps)>0,p
        spacing=np.median(gaps)
        if any(np.exp(r[3])>=2*spacing-1e-8 for g in groups.values() for r in g):
            print(p,spacing,sum(np.exp(r[3])>=2*spacing-1e-8 for g in groups.values() for r in g))
        for omit in ("All","Under two lines","Short letters"):
            for group,test,v in page(groups,rng if omit=="All" else rng2,omit,spacing):
                for name in names:
                    data[name,group,test][s].append(v)
    rows=[]
    for key,sheets in sorted(data.items()):
        n=sum(np.isfinite(v[0]) for values in sheets.values() for v in values)
        all_sheets=[mean(values) for values in sheets.values()]
        result=mean(all_sheets)
        actual=[v[0] for v in all_sheets if np.isfinite(v[0])]
        drops=[(sum(actual)-x)/(len(actual)-1) for x in actual]
        assert np.isfinite(result).all()
        baseline=.5 if key[-1]=="Wins" else 0
        r=[*key,n,len(actual),sum(x>baseline for x in actual),result[0],min(drops),max(drops),
           *np.quantile(result[1:],[.025,.5,.975]),N,sum(result[1:]>=result[0]-1e-9)]
        rows.append([round(float(x),6) if isinstance(x,float) else x for x in r])
        if key[2]=='Wins' and 'Within' not in key[1]:
            print(*rows[-1])
    with (grid.ROOT/"meaning/room-wins.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sample limit test pages sheets more score least most low mid high tries above".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
