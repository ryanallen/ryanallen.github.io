"""Separate shorter spellings from narrower words in the measured endings.

    python tools/room-length.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from collections import defaultdict

links=importlib.import_module("room-links")
edge=importlib.import_module("stack-edges")
N=5000


def items():
    ends={l:z for p,loc,x,y in links.stretch.step.pages() for l,z in zip(loc,x)}
    for p,l,bodies,flags,v in links.copies.sample():
        words=[(grid.words_of(b,False) or [""])[-1] for b in bodies]
        for i,w in enumerate(words):
            signs=edge.signs({"body":w})
            if not signs or "?" in signs:
                continue
            yield i,p,l,w,len(signs),v[1],ends[l],len(set(words))==1,flags["Both ways"]


def check(groups):
    rng=np.random.default_rng(398)
    dist=np.zeros(N+1)
    q=r=0.
    pages=set()
    count=kept=0
    for key,values in sorted(groups.items()):
        if len(values)<2:
            continue
        x,y=np.array(values).T
        if np.ptp(x)==0 or np.ptp(y)==0:
            continue
        pages.add(key[0])
        kept+=1
        count+=len(values)
        x=x-x.mean()
        y=y-y.mean()
        q+=x@x
        r+=y@y
        dist[0]+=x@y
        dist[1:]+=(rng.permuted(np.tile(x,(N,1)),axis=1)*y).sum(axis=1)
    if not kept:
        return [0,0,0]+["-"]*6
    v=dist/np.sqrt(q*r)
    return [len(pages),kept,count,v[0],*np.quantile(v[1:],[.025,.975]),N,
            sum(v[1:]<=v[0]+1e-10),sum(v[1:]>=v[0]-1e-10)]


def main():
    data=list(items())
    rows=[]
    for i,copy in enumerate(("ZL","Takahashi","Reference")):
        for label in ("All","Same last","Same three"):
            subset=[v for v in data if v[0]==i and (label=="All" or v[7 if label=="Same last" else 8])]
            if label=="Same three":
                assert len(subset)==51
            for measure in ("Sign count","Width","Same count","Same word"):
                grouped=defaultdict(list)
                for k,p,l,w,n,width,end,one,three in subset:
                    match=n if measure=="Same count" else w if measure=="Same word" else "-"
                    grouped[p,match].append((n if measure=="Sign count" else width,end))
                row=[copy,label,len(subset),measure,*check(grouped)]
                rows.append([round(float(v),6) if isinstance(v,float) else v for v in row])
                if i==0 or label=="All":
                    print(*rows[-1])
    with (grid.ROOT/"meaning/room-length.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy sample lines test pages groups used score low high tries below above".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
