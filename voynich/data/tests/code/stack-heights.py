"""Does the difference persist when the window moves to the height of the ink?

    python tools/stack-heights.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

backtest=importlib.import_module("stack-back")
fixed=backtest.fixed
N=10000
metrics=("Box width","Height","Ink center","Middle pixel","Line shift","Area","At middle pixel","On line")


def measure(arr,boxes,g,back):
    lines=[]
    for p,l,j,w,u,x,y in g:
        left,right=boxes[p].get((l,j-1)),boxes[p].get((l,j+1))
        _,a,b,_=boxes[p][l,j]
        if not left or not right or not left[1]+left[2]<a+b<right[1]+right[2]:
            continue
        t=(a+b-left[1]-left[2])/(right[1]+right[2]-left[1]-left[2])
        other=round(left[3]+t*(right[3]-left[3]))
        results=[]
        for h in (b-55,round(b-back)):
            v=arr[y-40:y+41,h-17:h+18]
            if v.shape!=(81,35):
                break
            rows=np.nonzero(v<np.mean(np.percentile(v,[10,90])))[0]-40
            if not len(rows):
                break
            lo,hi=np.percentile(rows,[2,98])
            mid=np.median(rows)
            out=[b-a,hi-lo,(lo+hi)/2,mid,other-y]
            out.extend(backtest.areas(arr,h,k) for k in (y,round(y+mid),other))
            if not np.isfinite(out).all():
                break
            results.extend(out)
        if len(results)==2*len(metrics):
            lines.append((l,int("@152" in u),results))
    return lines


def score(values,rng):
    if len({r[0] for r in values})<2 or len({r[1] for r in values})<2:
        return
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
    return len(v),total/count[:,None]


def main():
    data=fixed.cases()
    files=fixed.triples.paths(data.values())
    info={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    boxes=fixed.boxes.boxes(set(files)|{r[0] for r in fixed.light.ink.sample()})
    guide=backtest.guides(boxes)
    rng=np.random.default_rng(437)
    group=defaultdict(lambda:defaultdict(list))
    for p,path in files.items():
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        back=np.median([v for q,v in guide if q!=p])
        for (q,w),g in sorted(data.items()):
            if p!=q:
                continue
            r=score(measure(arr,boxes,g,back),rng)
            if r is not None:
                group[w in ("chedy","shedy")][p].append(r)
    pages=sorted(set(group[True])&set(group[False]))
    sheets=defaultdict(list)
    nums=np.zeros(2,int)
    for p in pages:
        vals=[]
        for j,k in enumerate((True,False)):
            nums[j]+=sum(n for n,d in group[k][p])
            vals.append(np.mean([d for n,d in group[k][p]],axis=0))
        sheets[info[p]].append(np.stack([*vals,vals[0]-vals[1]]))
    rows=[]
    total=np.mean([np.mean(g,axis=0) for g in sheets.values()],axis=0)
    for label,result in zip(("First two","Others","Difference"),total):
        for shift,block in zip(("Back 55","From right"),np.split(result,2,axis=1)):
            sd=block[1:].std(axis=0)
            z=np.divide(abs(block),sd,out=np.zeros_like(block),where=sd>1e-9)
            best=z.max(axis=1)
            for j,name in enumerate(metrics):
                v=block[:,j]
                row=[label,shift,name,len(pages),len(sheets),*nums,v[0],*np.quantile(v[1:],[.025,.5,.975]),
                     N,sum(abs(v[1:])>=abs(v[0])-1e-9),sum(best[1:]>=z[0,j]-1e-9)]
                rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
                if label=="Difference" or shift=="Back 55":
                    print(*rows[-1])
    with (grid.ROOT/"meaning/stack-heights.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group guide metric pages sheets two other diff low mid high tries either any".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
