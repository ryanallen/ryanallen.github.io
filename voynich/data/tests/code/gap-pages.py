"""Compare fixed spacing cutoffs with guesses that know the page.

    python tools/gap-pages.py sources/corpora
"""
from collections import defaultdict,Counter
from math import comb
import csv
import grid


def evaluate(copy,rows,omit):
    groups=defaultdict(list)
    for r in rows:
        p=r["line"].split(".")[0]
        if p!=omit and r[copy]!="Unclear":
            groups[p,r["pair"]].append((r["call"]=="Space",r[copy]=="Space"))
    dist=Counter({0:1})
    seen=spaces=total=free=other=0
    for group in groups.values():
        n=len(group)
        total+=n
        a=sum(v for v,w in group)
        b=sum(w for v,w in group)
        seen+=sum(v==w for v,w in group)
        spaces+=b
        other+=sum((2*(b-w)>=n-1)==w for v,w in group)
        if 0<a<n and 0<b<n:
            free+=n
        new=Counter()
        for overlap in range(max(0,a+b-n),min(a,b)+1):
            for score,count in dist.items():
                new[score+n-a-b+2*overlap]+=count*comb(b,overlap)*comb(n-b,a-overlap)
        dist=new
    hits=sum(v for k,v in dist.items() if k>=seen)
    assert dist[seen]>0
    return [copy.upper(),omit,total,seen,spaces,total-spaces,other,free,
            round(sum(k*v for k,v in dist.items())/sum(dist.values()),3),hits,sum(dist.values())]


def main():
    rows=grid.read_tsv(grid.ROOT/"meaning/gap-doubt.tsv")
    data=[]
    for tag in ("it","rf"):
        pages=sorted({r["line"].split(".")[0] for r in rows if r[tag]!="Unclear"})
        for omit in ["None",*pages]:
            data.append(evaluate(tag,rows,omit))
    print(*data,sep="\n")
    with (grid.ROOT/"meaning/gap-pages.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("copy omit n seen spaces joined other free mean hits trials".split())
        wr.writerows(data)


if __name__=="__main__":
    main()
