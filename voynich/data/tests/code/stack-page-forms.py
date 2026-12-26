"""Does the reference copy use the numbered shape more consistently on a page?

    python tools/stack-page-forms.py sources/corpora
"""
from collections import defaultdict
from itertools import combinations
import csv
import grid
import importlib
import numpy as np

hands=importlib.import_module("stack-hands")
N=2000


def page(data,rng):
    pool=defaultdict(list)
    forms=np.tile([t[4] for t in data],(N+1,1))
    for i,t in enumerate(data):
        pool[t[3]].append(i)
    for idx in pool.values():
        forms[1:,idx]=rng.permuted(forms[1:,idx],axis=1)
    nums=np.zeros((2,2),dtype=int)
    agree=np.zeros((2,2,N+1),dtype=int)
    for i,j in combinations(range(len(data)),2):
        a,b=data[i],data[j]
        if a[1]==b[1]:
            continue
        k=int(a[3]!=b[3]),int(a[0]!=b[0])
        nums[k]+=1
        agree[k]+=forms[:,i]==forms[:,j]
    for k,kind in enumerate(("Same","Different")):
        if nums[k].min()>0:
            yield kind,nums[k],agree[k]/nums[k,:,None]


def main():
    sheets=defaultdict(list)
    for item in hands.sample():
        sheets[item[6],item[7]].append(item)
    rng=np.random.default_rng(414)
    data=defaultdict(list)
    for (sheet,h),items in sorted(sheets.items()):
        for name,nums,v in page(items,rng):
            data[name].append((h,sheet,nums,v))
    rows=[]
    for name,groups in data.items():
        for h in ("Both","2","3"):
            keep=[t for t in groups if h in ("Both",t[0])]
            if not keep:
                continue
            a,b=np.mean([t[3] for t in keep],axis=0)
            diff=a-b
            n,m=np.sum([t[2] for t in keep],axis=0)
            drops=[(sum(t[3][0,0]-t[3][1,0] for t in keep if t[1]!=s)/(len(keep)-1))
                   for _,s,_,_ in keep] if len(keep)>1 else ["-"]
            row=[name,h,len(keep),n,m,a[0],b[0],diff[0],*np.quantile(diff[1:],[.025,.5,.975]),
                 N,sum(diff[1:]>=diff[0]-1e-9),sum(diff[1:]<=diff[0]+1e-9),min(drops),max(drops)]
            rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/stack-page-forms.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("word hand sheets n m same other diff low mid high tries above below least most".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
