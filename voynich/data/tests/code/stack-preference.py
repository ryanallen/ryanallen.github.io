"""Can a fake reader's preference for one shape explain the two page comparisons?

    python tools/stack-preference.py sources/corpora
"""
from collections import defaultdict
from itertools import combinations
import csv
import grid
import importlib
import numpy as np

forms=importlib.import_module("stack-page-forms")
N=2000


def sheet(items,kind,sd,rng):
    idx=defaultdict(list)
    pairs=defaultdict(list)
    for i,row in enumerate(items):
        idx[row[3]].append(i)
    for i,j in combinations(range(len(items)),2):
        a,b=items[i],items[j]
        if a[1]!=b[1]:
            pairs[a[3]==b[3],a[0]==b[0]].append((i,j))
    if len(pairs)!=4:
        return
    scores=rng.normal(size=(N,len(items)))
    pref={}
    for i,t in enumerate(items):
        key=(t[0],t[3] if kind=="Word on page" else "")
        if key not in pref:
            pref[key]=rng.normal(size=N)
        scores[:,i]+=sd*pref[key]
    labels=np.tile([t[4] for t in items],(N+1,1))
    for ids in idx.values():
        count=sum(labels[0,ids])
        labels[1:,ids]=np.argsort(np.argsort(scores[:,ids],axis=1),axis=1)>=len(ids)-count
        assert (labels[:,ids].sum(axis=1)==count).all()
    agree={}
    for k,v in pairs.items():
        a=np.zeros(N+1)
        for i,j in v:
            a+=labels[:,i]==labels[:,j]
        agree[k]=a/len(v)
    x,y=[agree[t,True]-agree[t,False] for t in (True,False)]
    return np.array([x,y,x-y])


def main():
    sheets=defaultdict(list)
    for t in forms.hands.sample():
        sheets[t[6],t[7]].append(t)
    assert len(sheets)==len({s for s,h in sheets})
    rng=np.random.default_rng(417)
    rows=[]
    for kind,sd in [("None",0)]+[(k,v) for k in ("Page","Word on page") for v in (.5,1,2)]:
        data=[]
        for key,items in sorted(sheets.items()):
            measures=sheet(items,kind,sd,rng)
            if measures is not None:
                data.append(measures)
        data=np.array(data)
        for j,name in enumerate(("Same","Different","Difference")):
            v=data[:,j,:].mean(axis=0)
            drops=(len(data)*v[0]-data[:,j,0])/(len(data)-1)
            row=[kind,sd,name,len(data),v[0],min(drops),max(drops),*np.quantile(v[1:],[.025,.5,.975]),N,
                 sum(v[1:]>=v[0]-1e-9),sum(v[1:]<=v[0]+1e-9)]
            rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/stack-preference.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule sd group sheets score least most low mid high tries above below".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
