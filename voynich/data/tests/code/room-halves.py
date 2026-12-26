"""Can the size of the writing on one part of a line predict another?

    python tools/room-halves.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

others=importlib.import_module("room-others")
ink=others.ink
N=1000


def sample():
    use={l:(p,src) for src,group,p,l,w,n,width,end,d in others.samples()}
    pages={p for p,src in use.values()}
    boxes=ink.b.boxes(pages)
    for p in sorted(pages):
        data=[]
        for r in grid.read_page(p,(grid.TEXT/(p+".txt")).read_text(encoding="utf8"),{}):
            l=r["locus"]
            if l not in use:
                continue
            words=grid.words_of(r["body"],False)[1:-1]
            line=[]
            for i,w in enumerate(words):
                b=boxes[p].get((l,i+2))
                if b and b[0]==w:
                    n=len(ink.b.edge.signs({"body":w}))
                    if n:
                        line.append((w,np.log((b[2]-b[1])/n),i%2,int(2*i>=len(words))))
            if len(line)>=6:
                data.append((l,line))
        if data:
            yield use[data[0][0]][1],p,data


def page(data,rng):
    words=defaultdict(list)
    measurements=[]
    positions=[]
    for i,(l,row) in enumerate(data):
        for w,x,a,b in row:
            words[w].append(len(measurements))
            measurements.append(x)
            positions.append((i,a,b))
    loc=np.array(positions)
    v=np.tile(measurements,(N+1,1))
    keep=np.zeros(len(positions),dtype=bool)
    center=np.zeros(len(positions))
    for ids in words.values():
        keep[ids]=len(set(loc[ids,0]))>=2
        center[ids]=v[0,ids].mean()
        v[1:,ids]=rng.permuted(v[1:,ids],axis=1)
    shared=rng.normal(0,.05,(N,len(data)))
    for j,split in enumerate(["Alternating","Halves"],1):
        for adjusted in (False,True):
            sides=[]
            for i in range(len(data)):
                valid=(loc[:,0]==i)&(keep if adjusted else True)
                groups=[np.flatnonzero(valid&(loc[:,j]==side)) for side in (0,1)]
                if min(map(len,groups))>=2:
                    means=np.array([v[:,g].mean(axis=1)-(center[g].mean() if adjusted else 0) for g in groups])
                    sides.append((i,means))
            if len(sides)<2:
                continue
            idx=[a for a,m in sides]
            a,b=np.array([m for _,m in sides]).transpose(1,2,0)
            left=np.tile(a[0],(N,1))
            right=rng.permuted(np.tile(b[0],(N,1)),axis=1)
            a=np.vstack([a,a[1:]+shared[:,idx],left])
            b=np.vstack([b,b[1:]+shared[:,idx],right])
            a-=a.mean(axis=1,keepdims=True)
            b-=b.mean(axis=1,keepdims=True)
            yield split,"Spelling" if adjusted else "Raw",len(sides),np.array([
                (a*a).sum(axis=1),(b*b).sum(axis=1),(a*b).sum(axis=1)])


def main():
    rng=np.random.default_rng(406)
    groups=defaultdict(list)
    for src,p,data in sample():
        for split,adjust,n,scores in page(data,rng):
            groups[src,split,adjust].append((p,n,scores))
            groups["Both",split,adjust].append((p,n,scores))
    rows=[]
    for key,items in sorted(groups.items()):
        a,b,c=np.sum([v for p,n,v in items],axis=0)
        cor=c/np.sqrt(a*b)
        assert np.all(np.isfinite(cor))
        row=[*key,len(items),sum(n for p,n,v in items),cor[0],N]
        for v in np.split(cor[1:],3):
            row.extend([*np.quantile(v,[.025,.5,.975]),sum(v>=cor[0]-1e-10)])
        rows.append([round(float(x),5) if isinstance(x,float) else x for x in row])
        print(*rows[-1])
    with (grid.ROOT/"meaning/room-halves.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group split rule pages lines score tries a mix b high c shared d higher e apart f above".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
