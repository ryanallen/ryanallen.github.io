"""Separate doubtful boundaries inside the last word from all the others.

    python tools/room-last-space.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("room-edge-back")
N=2000


def score(words):
    a=[len(grid.eva_signs(w)) for w in words]
    return a[-1]-sum(a[1:-1])/(len(a)-2)


def readings(closed,opened,rng):
    assert "".join(closed)=="".join(opened) and len(closed)>=3
    start=len(opened)-1
    while len("".join(opened[start:]))<len(closed[-1]):
        start-=1
    assert "".join(opened[start:])==closed[-1]
    last=closed[:-1]+opened[start:]
    body=opened[:start]+[closed[-1]]
    base=score(closed)
    full=score(opened)
    values=np.array([base,score(last),score(body),full,full-base,
                     float(last!=closed),float(body!=closed)])
    k=len(opened)-len(closed)
    if k==0:
        return values,np.zeros(N)
    sizes=np.array([len(grid.eva_signs(w)) for w in opened])
    assert sum(sizes)==sum(len(grid.eva_signs(w)) for w in closed)
    certain=np.argsort(np.argsort(rng.random((N,len(opened)-1)),axis=1),axis=1)>=k
    first=certain.argmax(axis=1)
    final=certain[:,::-1].argmax(axis=1)
    left=sizes.cumsum()[first]
    right=sizes[::-1].cumsum()[final]
    shuffled=right-(sizes.sum()-left-right)/(len(closed)-2)
    return values,full-shuffled


def compare(data,j,rng):
    groups=defaultdict(list)
    for p,margin,flags,v,end in data:
        groups[p,margin].append((end,v[j],v[j+3]))
    rows=[]
    total=0
    sums=np.zeros((2,7))
    trades=np.zeros((N,7))
    gaps=np.zeros(N)
    lines=0
    for items in groups.values():
        n=sum(v[0] for v in items)
        if n==0 or n==len(items):
            continue
        items.sort(key=lambda v:not v[0])
        x,fake=[np.array(v) for v in zip(*(readings(c,o,rng) for e,c,o in items))]
        sums[0]+=x[:n].sum(axis=0)
        sums[1]+=n*x[n:].mean(axis=0)
        gaps+=fake[:n].sum(axis=0)-n*fake[n:].mean(axis=0)
        weights=np.r_[np.ones(n),np.full(len(items)-n,-n/(len(items)-n))]
        perm=rng.permuted(np.tile(weights,(N,1)),axis=1)
        trades+=np.einsum("ij,jk->ik",perm,x)
        total+=n
        lines+=len(items)-n
    assert total==86
    for i,tag in enumerate(("Closed","Last","Body","Open","Change","Doubt last","Doubt other")):
        end,other=sums[:,i]/total
        for test in (("Position","Gaps") if tag=="Change" else ("Position",)):
            d=(trades[:,i] if test=="Position" else gaps)/total
            diff=end-other
            row=[("ZL","IT","RF")[j],tag,test,total,lines,end,other,diff,
                 *np.quantile(d,[.025,.5,.975]),N,sum(d>=diff-1e-9),sum(d<=diff+1e-9)]
            yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def main():
    rng=np.random.default_rng(465)
    data=list(src.locations())
    rows=[r for j in range(3) for r in compare(data,j,rng)]
    with (grid.ROOT/"meaning/room-last-space.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy rule shuffle ends inside end other difference low mid high tries above below".split())
        w.writerows(rows)
    for row in rows:
        print(*row)
    print(len(rows))


if __name__=="__main__":
    main()
