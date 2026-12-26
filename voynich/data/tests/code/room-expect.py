"""Estimate space on two lines using only the starting positions and other lines.

    python tools/room-expect.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

clear=importlib.import_module("room-clearance")
N=2000


def estimates(lines,boxes,a,b):
    widths=defaultdict(list)
    sizes=defaultdict(list)
    margins=[]
    units=[]
    gaps=[]
    for l,row in lines.items():
        if l in (a,b):
            continue
        prev=None
        for j,w in enumerate(row,1):
            v=boxes.get((l,j))
            if not v or w!=v[0] or not w:
                prev=None
                continue
            _,x,y,_=v
            n=len(grid.eva_signs(w))
            if prev is not None and prev<=x:
                gaps.append(x-prev)
            prev=y
            if j==len(row):
                margins.append(y)
            widths[w].append(y-x)
            sizes[n].append(y-x)
            units.append((y-x)/n)
    if len(margins)<5 or not gaps:
        return
    margin=np.percentile(margins,90)
    gap=np.median(gaps)
    unit=np.median(units)
    def predict(w):
        n=len(grid.eva_signs(w))
        if w in widths:
            return np.median(widths[w])
        if n in sizes:
            return np.median(sizes[n])
        return n*unit
    result=[]
    for l in (a,b):
        first=boxes.get((l,1))
        if not first or first[0]!=lines[l][0] or margin<=first[1]:
            return
        total=sum(predict(w) for w in lines[l])+gap*(len(lines[l])-1)
        result.append((margin-first[1])/total)
    return result


def sample():
    lines=defaultdict(dict)
    valid={p for p,v in clear.strips.dots.pages().items() if v[1]}
    boxes=clear.strips.dots.boxes.boxes(valid)
    for r in grid.read_voynich():
        if r["page"] in valid and r["unit"]=="P" and not r["sequence"]:
            lines[r["page"]][r["locus"]]=grid.words_of(r["body"],False)
    for p,s,old,groups in clear.sample():
        cache={}
        def estimate(a,b):
            if (a,b) not in cache:
                cache[a,b]=estimates(lines[p],boxes[p],a,b)
            return cache[a,b]
        yield p,s,groups,estimate

def compare(g,estimate,rng):
    pairs=[]
    for i,u in enumerate(g):
        for j,v in enumerate(g):
            if u[1]!=2 or v[1]!=0 or u[0]==v[0]:
                continue
            pred=estimate(u[0],v[0])
            if pred:
                pairs.append((i,j,*pred))
    if not pairs:
        return
    i,j=np.array([r[:2] for r in pairs]).T
    bottom,top=np.array([r[2:] for r in pairs]).T
    widths=np.array([r[5] for r in g])
    ids=np.tile(np.arange(len(g)),(N+1,1))
    ids[1:]=rng.permuted(ids[1:],axis=1)
    actual=np.log(widths[ids[:,i]]/widths[ids[:,j]])
    change=np.log(bottom/top)
    crowded=np.log(np.clip(bottom,.8,1.2)/np.clip(top,.8,1.2))
    for name,use in [("All",bottom>0),("Within 10%",abs(change)<=np.log(1.1)),
                     ("Within 5%",abs(change)<=np.log(1.05)),("Less below",change<0),
                     ("More below",change>0),("Less by 10%",change<-np.log(1.1))]:
        if not use.any():
            continue
        def rate(v):
            return ((v[:,use]>1e-9)+.5*(abs(v[:,use])<=1e-9)).mean(axis=1)
        yield name,int(use.sum()),np.stack([rate(actual),rate(actual+np.log(1.1)),rate(actual+crowded)])


def main():
    rng=np.random.default_rng(443)
    scores=defaultdict(lambda:defaultdict(list))
    pairs=defaultdict(int)
    counts=defaultdict(int)
    for p,s,groups,estimate in sample():
        page=defaultdict(list)
        for g in groups.values():
            for k,n,v in compare(g,estimate,rng):
                page[k].append(v)
                pairs[k]+=n
                counts[k]+=1
        for k,v in page.items():
            scores[k][s].append(np.mean(v,axis=0))
    out=[]
    for k,sheets in scores.items():
        values=np.mean([np.mean(v,axis=0) for v in sheets.values()],axis=0)
        real=values[0,0]
        for model,d in zip(("Mix","Growth","Fit"),values[:,1:]):
            row=[k,model,len(sheets),sum(map(len,sheets.values())),counts[k],pairs[k],
                 real,*np.quantile(d,[.025,.5,.975]),N,sum(d>=real-1e-9),sum(d<=real+1e-9)]
            out.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            print(*out[-1])
    with (grid.ROOT/"meaning/room-expect.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule model sheets pages types pairs score low mid high tries above below".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
