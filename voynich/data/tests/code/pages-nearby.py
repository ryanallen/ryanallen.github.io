"""Can words borrowed from the preceding page favor the inside of a fold?

    python tools/pages-nearby.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("pages-faces")
N=500


def simulate(rng,pages,words,meta,sheets,method):
    pool=Counter(w for p in pages for w in words[p])
    base=np.array(list(pool.values()))/sum(pool.values())
    sides={}
    for key,group,(a,b,c,d),ws in sheets:
        sides[a]=sides[d]=(key,0)
        sides[b]=sides[c]=(key,1)
    profiles={}
    piles={}
    last=-10
    for p in sorted(pages,key=lambda p:meta[p][-1]):
        size=len(words[p])
        seq=meta[p][-1]
        pr=base
        if method=="Faces":
            if p not in sides:
                continue
            key=sides[p]
            if key not in piles:
                piles[key]=rng.multinomial(1500,base,N)/1500
            pr=piles[key]
        elif method!="Book" and method and seq==last+1:
            pr=(1-method)*base+method*prev
        if method=="Book":
            c=Counter(words[p])
            counts=np.array([[c[w] for w in pool]])
        else:
            counts=rng.multinomial(size,pr,size=N)
            prev=counts/size
        if p in sides:
            probs=np.array([src.src.prob(size,n) for n in range(size+1)])
            profiles[p]=probs[counts]
        last=seq
    def common(a,b):
        return (profiles[a]*profiles[b]).sum(axis=1)
    for key,group,(a,b,c,d),ws in sheets:
        yield meta[c][-1]-meta[b][-1]==1,common(b,c),common(a,d)

def rows():
    meta,words=src.src.sample()
    grouped=defaultdict(list)
    for sheet in src.sample():
        grouped[meta[sheet[2][0]][:-1]].append(sheet)
    rng=np.random.default_rng(478)
    real={}
    for method in ("Book",0,.25,.5,.75,"Faces"):
        data=[]
        for key,sheets in sorted(grouped.items()):
            pages=[p for p in meta if meta[p][:-1]==key]
            data.extend(simulate(rng,pages,words,meta,sheets,method))
        for name in ("All","Facing","Apart"):
            pairs=[(a,b) for facing,a,b in data if name in ("All","Facing" if facing else "Apart")]
            a,b=np.mean(pairs,axis=0)
            diff=a-b
            level=(a+b)/2
            if method=="Book":
                real[name]=diff[0],level[0]
            target,shared=real[name]
            yield [method,name,len(pairs),a.mean(),b.mean(),diff.mean(),*np.quantile(diff,[.025,.975]),
                   len(diff),sum(diff>=target-1e-9),sum(level<=shared+1e-9),
                   sum((diff>=target-1e-9)&(level<=shared+1e-9))]


def main():
    with (grid.ROOT/"meaning/pages-nearby.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy scope sheets inside outside diff low high tries above level both".split())
        for row in rows():
            out=[round(float(v),6) if isinstance(v,float) else v for v in row]
            w.writerow(out)
            print(*out)


if __name__=="__main__":
    main()
