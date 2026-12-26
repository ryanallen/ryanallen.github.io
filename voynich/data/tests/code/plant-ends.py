"""Compare exact short spellings across plant pages at a drawing, at the edge and elsewhere."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

visitor = importlib.import_module("plant-visitor")
warm = visitor.warm
code = visitor.node[:visitor.node.index("  const usual=")] + """
  w.p.tinyGap=true;
""" + visitor.node[visitor.node.index("  lines.push"):]


def places(t,w):
    for j,(p,ls) in enumerate(zip(t["pages"][2:],t["lines"][2:],strict=True)):
        for n,_,_,g,locus in ls:
            for i in range(1,n):
                key = p[0],locus,i
                if key in w and i not in g:
                    yield j, (2 if i==n-1 else int(i+1 in g)), key


def scores(groups,seed,drop,size,reps=999):
    rng = np.random.default_rng(607000+seed)
    rows = [(p,g,v) for p,g,v,n in groups if size==n and
            not (drop and v in {"s","sy","d","dy"})]
    kinds = {v:i for i,v in enumerate(sorted({v for _,_,v in rows}))}
    counts = np.zeros((3,78,len(kinds)),dtype=np.int64)
    middle = defaultdict(list)
    for p,g,v in rows:
        counts[g,p,kinds[v]] += 1
        if g!=2:
            middle[p].append(kinds[v])
    a,b,c = counts
    totals = counts.sum(axis=2)
    full = counts.sum(axis=1)
    def pairs(x,y):
        return x.sum()*y.sum()-x@y
    def matches(i,j):
        den = pairs(totals[i],totals[j])
        assert den>0
        return (full[i]@full[j]-(counts[i]*counts[j]).sum())/den
    aa,bb,cc,ba,bc = (matches(i,j) for i,j in [(0,0),(1,1),(2,2),(1,0),(1,2)])
    ordinary = bb+aa-2*ba
    ends = bb+cc-2*bc
    # Reassign the drawing labels within the same page. The counts per page stay fixed.
    swap = np.zeros((reps,len(kinds)),dtype=np.int64)
    inner_a = np.zeros(reps,dtype=np.int64)
    across = np.zeros(reps,dtype=np.int64)
    end = np.zeros(reps,dtype=np.int64)
    can = 0
    for p,vs in middle.items():
        n = totals[1,p]
        if n and n<len(vs) and len(set(vs))>1:
            can += n
            take = rng.random((reps,len(vs))).argsort(axis=1)[:,:n]
            col = np.asarray(vs)[take]
            hist = np.zeros_like(swap)
            np.add.at(hist,(np.arange(reps)[:,None],col),1)
        else:
            hist = b[p][None,:]
        rest = a[p]+b[p]-hist
        swap += hist
        inner_a += (rest*rest).sum(1)
        across += (rest*hist).sum(1)
        end += hist@c[p]
    left = full[0]+full[1]-swap
    zaa = ((left*left).sum(1)-inner_a)/pairs(totals[0],totals[0])
    zba = ((left*swap).sum(1)-across)/pairs(totals[0],totals[1])
    zbc = (swap@full[2]-end)/pairs(totals[1],totals[2])
    gain = zaa-cc+2*(zbc-zba)
    return [size,"Without" if drop else "All",*totals.sum(1),can,ba,bc,ordinary,ends,
            ordinary-ends,gain.mean(),sum(gain>=ordinary-ends-1e-12)]


def rows():
    t,w,_ = visitor.context()
    points = list(places(t,w))
    assert sum(g for _,g,_ in points if g==1)==323
    def trial(seed):
        words = warm.generate(dict(t,on=False),seed,"Little",w,code) if seed else w
        groups = [(p,g,words[k],warm.long.unused.shape(words[k])[1]) for p,g,k in points]
        return [["Fake" if seed else "Book",seed,*scores(groups,seed,drop,size)]
                for size in (1,2) for drop in (False,True)]
    with ThreadPoolExecutor(3) as pool:
        for result in pool.map(trial,[0]+[607000+i*100 for i in range(12)]):
            yield from result


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-ends.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("text seed size keep middle gap last movable basic edge distmid distend gain mean high".split())
        for row in data:
            wr.writerow([round(float(v),7) if isinstance(v,float) else v for v in row])
    for i in range(4):
        print(data[i][:4],np.array(data[i][4:]).round(5))
        x = np.array([r[4:] for r in data[i+4::4]])
        print("fake",x.mean(0).round(5),"range",x[:,-3].min(),x[:,-3].max())
