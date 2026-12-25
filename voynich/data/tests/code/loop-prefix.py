"""Do the shared reading differences favor the letters o or qo before them?

    python tools/loop-prefix.py sources/corpora
"""
from collections import Counter,defaultdict
from math import comb
import csv
import importlib
import grid

ls=importlib.import_module("loop-same")


def test(groups):
    n=a=b=c=free=0
    dist=Counter({0:1})
    for g in groups.values():
        m=len(g)
        x=sum(t for t,y in g)
        y=sum(u for t,u in g)
        n+=m
        a+=x
        b+=y
        c+=sum(t and u for t,u in g)
        if 0<x<m and 0<y<m:
            free+=y
        nxt=Counter()
        for v in range(max(0,x+y-m),min(x,y)+1):
            for total,count in dist.items():
                nxt[total+v]+=count*comb(x,v)*comb(m-x,y-v)
        dist=nxt
    assert dist[c]>0
    mean=sum(i*v for i,v in dist.items())/sum(dist.values())
    high=sum(v for i,v in dist.items() if i>=c)/sum(dist.values())
    return [a,c,n-a,b-c,free,round(mean,4),round(high,6)]


def main():
    zl=ls.lr.read(grid.read_voynich())
    sites=list(ls.sample())
    rows=[]
    for pair in ("tk","pf"):
        for strict in (False,True):
            for which in ("Both","IT","RF"):
                for initial in [pair,*pair]:
                    groups=defaultdict(list)
                    for l,i,j,u,v,w,ok in sites:
                        if u not in initial or v not in pair or w not in pair or (strict and not ok):
                            continue
                        change={"Both":u!=v==w,"IT":u!=v,"RF":u!=w}[which]
                        before=zl[l][i-1][:j-1]
                        groups[l.split(".")[0],u].append((before in {"o","qo"},change))
                    rows.append([pair,"Agree" if strict else "Any",which,initial,*test(groups)])
                    if len(initial)==2 or which=="Both":
                        print(*rows[-1])
    with (grid.ROOT/"meaning/loop-prefix.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("pair neighbors reader letter prefix hits rest other free expected high".split())
        wr.writerows(rows)


if __name__=="__main__":
    main()
