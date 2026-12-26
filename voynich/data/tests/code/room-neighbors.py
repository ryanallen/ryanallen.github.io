"""Compare changes of size from one line to the next in two sets of words.

    python tools/room-neighbors.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

raw=importlib.import_module("room-unscaled")
N=5001


def pairs(data,rng):
    locs=[]
    words=defaultdict(list)
    values=[]
    lines=[]
    for i,(l,row) in enumerate(data):
        lines.append(int(l.split(".")[1]))
        for w,x,a,b in row:
            words[w].append(len(values))
            locs.append((i,a,b))
            values.append(x)
    locs=np.array(locs)
    values=np.array(values)
    mixed=np.tile(values,(N,1))
    centered=np.zeros(len(values))
    keep=np.zeros(len(values),dtype=bool)
    for ids in words.values():
        mixed[:,ids]=rng.permuted(mixed[:,ids],axis=1)
        centered[ids]=values[ids].mean()
        keep[ids]=len(set(locs[ids,0]))>1
    grad=.05*(np.array(lines)-min(lines))/max(1,np.ptp(lines))
    scale=rng.normal(0,.05,(N,len(data)))
    noise=rng.normal(0,.05,(N,len(data),2))
    for j,name in enumerate(["Alternating","Halves"],1):
        for label,mask in [("Raw",np.ones(len(values),bool)),("Spelling",keep)]:
            valid=[]
            for i in range(len(lines)):
                idx=[np.flatnonzero(mask&(locs[:,0]==i)&(locs[:,j]==side)) for side in (0,1)]
                if min(map(len,idx))<2:
                    continue
                sides=[]
                for side,g in enumerate(idx):
                    sub=centered[g].mean() if label=="Spelling" else 0
                    obs=values[g].mean()-sub
                    base=mixed[:,g].mean(axis=1)-sub
                    sides.append(np.array([np.full(N,obs),base,base+grad[i],base+scale[:,i],base+noise[:,i,side]]))
                valid.append((lines[i],np.array(sides)))
            for section in ("Next used","Consecutive"):
                i=0
                while i+1<len(valid):
                    a,x=valid[i]
                    b,y=valid[i+1]
                    if section=="Consecutive" and b!=a+1:
                        i+=1
                        continue
                    yield name,label,section,y-x
                    i+=2


def main():
    rng=np.random.default_rng(410)
    totals=defaultdict(lambda:np.zeros((3,5,N)))
    count=defaultdict(int)
    used=defaultdict(set)
    for src,p,rows in raw.source():
        for split,label,section,delta in pairs(raw.convert(rows,"Original"),rng):
            x,y=delta
            v=np.array([x*x,y*y,x*y])
            sign=rng.choice([-1,1],N)
            v[2,0]*=sign
            v[2,0,0]=x[0,0]*y[0,0]
            for group in (src,"Both"):
                key=(group,split,label,section)
                totals[key]+=v
                count[key]+=1
                used[key].add(p)
    rows=[]
    for key,(a,b,c) in sorted(totals.items()):
        cor=c/np.sqrt(a*b)
        assert np.isfinite(cor).all()
        book=cor[0,0]
        row=[*key,len(used[key]),count[key],book,N-1]
        for v in cor[:,1:]:
            row.extend([np.median(v),sum(v>=book-1e-10)])
        rows.append([round(float(v),6) if isinstance(v,float) else v for v in row])
        if key[0]=="Both":
            print(*rows[-1])
    with (grid.ROOT/"meaning/room-neighbors.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group split rule section pages pairs book n flip a mix b slow c line d noise e".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
