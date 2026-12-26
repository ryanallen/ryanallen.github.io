"""Compare the last word within the same page, margin or paragraph position.

    python tools/room-paragraph-stop.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

edges=importlib.import_module("room-edge-back")
N=2000


def contrast(data,j,question,rule,rng):
    blocks=defaultdict(list)
    for p,place,flags,versions,end in data:
        words=versions[j]
        if len(words)<3:
            continue
        a=[len(grid.eva_signs(w)) for w in words]
        d=a[-1]-np.mean(a[1:-1])
        short=place=="Short"
        group,target=(end,short) if question=="Margin" else (short,end)
        blocks[p,group,len(words) if rule=="Exact" else 0].append((target,len(words),d))
    totals=defaultdict(list)
    for (p,group,count),rows in blocks.items():
        counts=np.array([v[1] for v in rows])
        targets=np.array([v[0] for v in rows])
        good=~targets[None,:]&targets[:,None]
        if rule=="One":
            good&=abs(counts[None,:]-counts[:,None])<=1
        matches=np.flatnonzero(good.any(axis=1))
        if not len(matches):
            continue
        weights=good[matches].sum(axis=1)
        coef=-(good[matches]/weights[:,None]).sum(axis=0)
        coef[matches]+=1
        values=np.tile(np.array([v[2] for v in rows]),(N+1,1))
        values[1:]=rng.permuted(values[1:],axis=1)
        dif=(values*coef).sum(axis=1)
        name=("End" if group else "Within") if question=="Margin" else ("Short" if group else "Full")
        for k in (name,"Together"):
            totals[k].append((p,len(matches),good.sum(),dif))
    for key,g in totals.items():
        n=sum(v[1] for v in g)
        d=sum(v[3] for v in g)/n
        row=[("ZL","IT","RF")[j%3],"Open" if j>=3 else "Closed",question,key,rule,
             len({v[0] for v in g}),n,sum(v[2] for v in g),d[0],
             *np.quantile(d[1:],[.025,.5,.975]),N,sum(d[1:]>=d[0]-1e-10),sum(abs(d[1:])>=abs(d[0])-1e-10)]
        yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def main():
    data=list(edges.locations())
    rng=np.random.default_rng(464)
    rows=[]
    for j in range(6):
        for question in ("Margin","Paragraph"):
            for rule in ("Any","One","Exact"):
                for row in contrast(data,j,question,rule,rng):
                    rows.append(row)
                    if not j or (row[3]=="Together" and row[4]=="Any"):
                        print(*row)
    with (grid.ROOT/"meaning/room-paragraph-stop.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy gaps test group rule pages lines pairs extra low mid high tries above either".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
