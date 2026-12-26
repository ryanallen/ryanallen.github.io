"""Check whether placement matters for the amount of light inside the loops.

    python tools/stack-back.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

fixed=importlib.import_module("stack-light-boxes")
N=10000
methods=("Original","From right","Back 55","Quarter","Nine tenths","Above","Below")


def guides(boxes):
    result=[]
    for row in grid.read_tsv(grid.ROOT/"meaning/stack-ink.tsv"):
        if row["x"]=="-":
            continue
        l=row["line"]
        p=l.split(".")[0]
        b=boxes[p][l,int(row["word"])]
        result.append((p,b[2]-int(row["x"])))
    return result


def areas(arr,x,y):
    v=arr[y-21:y+22,x-17:x+18]
    if v.shape!=(43,35):
        return np.nan
    black=v<np.percentile(v,[10,90]).mean()
    return fixed.light.ink.measure(arr,x,y)[1] if black.any() else 0


def values(g,arr,boxes,back,rng):
    values=[]
    for p,l,j,w,u,x,y in g:
        _,a,b,_=boxes[p][l,j]
        points=[(x,y),(round(b-back),y),(b-55,y),(round(a+.25*(b-a)),y),
                (round(a+.9*(b-a)),y),(x,y-45),(x,y+45)]
        values.append((l,int("@152" in u),[areas(arr,i,h) for i,h in points]))
    lines=np.array([row[0] for row in values])
    labels=np.array([row[1] for row in values])
    v=np.array([row[2] for row in values])
    if not np.isfinite(v).all():
        return
    flags=np.tile(labels,(N+1,1))
    flags[1:]=rng.permuted(flags[1:],axis=1)
    a=labels.sum()
    total=(flags@v)*len(labels)-a*v.sum(axis=0)
    count=np.full(N+1,a*(len(labels)-a))
    for line in sorted(set(lines)):
        idx=lines==line
        if idx.sum()>1:
            q=flags[:,idx]
            s=q.sum(axis=1)
            total-=(q@v[idx])*idx.sum()-s[:,None]*v[idx].sum(axis=0)
            count-=s*(idx.sum()-s)
    assert count.min()>0
    return len(v),(v==0).sum(axis=0),total/count[:,None]


def main():
    data=fixed.cases()
    files=fixed.triples.paths(data.values())
    info={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    boxes=fixed.boxes.boxes(set(files)|{r[0] for r in fixed.light.ink.sample()})
    guide=guides(boxes)
    rng=np.random.default_rng(435)
    pages=defaultdict(lambda:defaultdict(list))
    for p,path in files.items():
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        back=np.median([v for q,v in guide if q!=p])
        for (q,w),g in sorted(data.items()):
            if p!=q:
                continue
            stats=values(g,arr,boxes,back,rng)
            if stats is None:
                print("off page",p,w)
                continue
            names=["First two"] if w in ("chedy","shedy") else ["Other words",str(len(w))+" characters"]
            for key in names:
                pages[key][p].append(stats)
    rows=[]
    for name,group in sorted(pages.items()):
        sheets=defaultdict(list)
        for p,words in group.items():
            sheets[info[p]].append(np.mean([r[2] for r in words],axis=0))
        n=sum(r[0] for g in group.values() for r in g)
        empty=np.sum([r[1] for g in group.values() for r in g],axis=0)
        scores=np.mean([np.mean(g,axis=0) for g in sheets.values()],axis=0)
        sd=scores[1:].std(axis=0)
        z=np.divide(abs(scores),sd,out=np.zeros_like(scores),where=sd>1e-9)
        maxima=z.max(axis=1)
        for j,label in enumerate(methods):
            v=scores[:,j]
            row=[name,label,len(group),len(sheets),n,empty[j],v[0],*np.quantile(v[1:],[.025,.5,.975]),
                 N,sum(v[1:]<=v[0]+1e-9),sum(abs(v[1:])>=abs(v[0])-1e-9),
                 sum(maxima[1:]>=z[0,j]-1e-9)]
            rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            if name in ("First two","Other words") or j==1:
                print(*rows[-1])
    with (grid.ROOT/"meaning/stack-back.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group guide pages sheets words empty diff low mid high tries below either any".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
