"""Measure the same-line advantage before and after subtracting a bend."""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

bend=importlib.import_module("round-bend")
q=bend.q
compare=importlib.import_module("round-ruler")
N=1000


def scores(rows,refs,rng):
    by=defaultdict(list)
    for row in rows:
        by[row[0]].append(row)
    take=[]
    size=[]
    curve=[]
    for l,g in sorted(by.items()):
        if len(g)<2:
            continue
        fit=bend.bend(refs[l],[r[1] for r in g])
        if fit is None:
            continue
        size.append(fit[0])
        curve.extend(fit[1])
        take.extend(g)
    n=len(size)
    if n<2:
        return
    k=np.array(size)
    flip=k*rng.choice([-1,1],size=(N,n))
    other=k[(np.arange(n)+rng.integers(1,n,size=(N,n)))%n]
    stack=np.vstack([np.zeros(n),k,flip,other])
    lineidx={l:i for i,l in enumerate(dict.fromkeys(r[0] for r in take))}
    values=np.array([r[3] for r in take])-stack[:,[lineidx[r[0]] for r in take]]*curve
    return compare.paired(values,take)


def measured():
    meta=q.height.eligible()
    sheets={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["page"] in meta}
    groups=q.positions()
    files=q.height.triples.paths([[(p,) for p in groups]])
    assert set(files)==set(groups)<=set(meta)
    rng=np.random.default_rng(519)
    for p,path in sorted(files.items()):
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        rows=q.offsets(arr,groups[p],rng)
        refs={g[0][0]:pts for pts,g in groups[p]}
        result=scores(rows,refs,rng)
        if result:
            yield meta[p],sheets[p],*result


def results():
    seen=list(measured())
    for hand in "123":
        records=[(s,n,v) for h,s,n,v in seen if h==hand]
        for skip in ["None"]+sorted({s for s,_,_ in records}):
            pick=[(n,v) for s,n,v in records if skip!=s]
            if not pick:
                continue
            v=np.mean([a for _,a in pick],axis=0)
            for rule,mix in zip(["Random direction","Another line"],np.split(v[2:],2)):
                yield [hand,skip,rule,len(pick),sum(n for n,_ in pick),v[0],v[1],v[0]-v[1],
                       mix.mean(),*np.quantile(mix,[.025,.975]),sum(mix<=v[1]+1e-9)]


if __name__=="__main__":
    example=[(l,x,2,l,0) for l in range(3) for x in (4,5)]
    lines={l:[(x,x+2) for x in range(10)] for l in range(3)}
    n,r=scores(example,lines,np.random.default_rng(0))
    assert n==3 and np.allclose(r,4/3)
    data=list(results())
    with (grid.ROOT/"meaning/round-left.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("hand skip rule pages pairs straight curve change mixed low high assmall".split())
        for row in data:
            row=[round(float(x),5) if isinstance(x,float) else x for x in row]
            wr.writerow(row)
            if row[1]=="None":
                print(*row)
    print(len(data),"rows")
