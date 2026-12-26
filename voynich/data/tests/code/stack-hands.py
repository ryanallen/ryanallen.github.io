"""How much does the frequency of a numbered form vary among hands and pages?

    python tools/stack-hands.py sources/corpora
"""
from collections import defaultdict
from itertools import combinations
import csv
import grid
import importlib
import numpy as np

forms=importlib.import_module("stack-forms")
N=5000


def sample():
    meta={r["page"]:(r["sheet"],r["hand"]) for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    for group,p,l,sel,f,a,b in forms.sample():
        sheet,h=meta[p]
        if group=="B" and h in ("2","3"):
            yield p,l,sel,f,a,b,sheet,h


def compare(data,rng):
    use=defaultdict(list)
    sheets=defaultdict(set)
    hands={}
    for i,(p,l,sel,f,a,b,s,h) in enumerate(data):
        use[p].append(i)
        sheets[s].add(p)
        assert hands.setdefault(s,h)==h
    v=np.tile([t[4] for t in data],(N+1,1))
    v[1:]=rng.permuted(v[1:],axis=1)
    rates={p:v[:,ids].mean(axis=1) for p,ids in use.items()}
    keys=sorted(sheets)
    means=np.array([np.mean([rates[p] for p in sorted(sheets[s])],axis=0) for s in keys])
    ids=np.array([hands[s]=="2" for s in keys])
    lab=rng.permuted(np.tile(ids,(N,1)),axis=1)
    a,b=means[ids].mean(axis=0),means[~ids].mean(axis=0)
    hand=abs(a-b)
    other=abs((lab*means[:,0]).sum(axis=1)/sum(ids)-((~lab)*means[:,0]).sum(axis=1)/sum(~ids))
    x,y=np.array(list(combinations(range(len(keys)),2))).T
    same=ids[x]==ids[y]
    gaps=[]
    for i,j in zip(x,y):
        gaps.append(np.mean([abs(rates[p]-rates[q]) for p in sorted(sheets[keys[i]]) for q in sorted(sheets[keys[j]])],axis=0))
    gaps=np.array(gaps)
    close=gaps[same].mean(axis=0)
    far=gaps[~same].mean(axis=0)
    delta=far-close
    equal=lab[:,x]==lab[:,y]
    moved=(~equal*gaps[:,0]).sum(axis=1)/sum(~same)-(equal*gaps[:,0]).sum(axis=1)/sum(same)
    for title,left,right,val,new in [("Hand means",a,b,hand,other),("Page gaps",close,far,delta,moved)]:
        yield [title,len(data),len(use),sum(ids),sum(~ids),left[0],right[0],val[0],
               *np.quantile(val[1:],[.025,.5,.975]),sum(val[1:]>=val[0]-1e-9),
               *np.quantile(new,[.025,.5,.975]),sum(new>=val[0]-1e-9),N]


def main():
    data=list(sample())
    rows=[]
    rng=np.random.default_rng(411)
    for f in ("ch","sh"):
        for sample_name in ("All","Other lines"):
            use=[t for t in data if t[3]==f and (sample_name=="All" or not t[2])]
            for r in compare(use,rng):
                rows.append([f,sample_name]+[round(float(v),6) if isinstance(v,float) else v for v in r])
                print(*rows[-1])
    with (grid.ROOT/"meaning/stack-hands.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("word sample test n pages a b x y diff low mean high more lower middle upper above tries".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
