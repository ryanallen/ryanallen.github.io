"""Does sharing the errors in a fitted line account for nearby openings lining up?"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

q=importlib.import_module("round-line")
N=1000


def simulate(refs,rows,rng):
    # Scatter the measured offsets again, then give the points on each line
    # the same fitted intercept and slope errors.
    v=np.array([r[3] for r in rows])
    mixed=rng.permuted(np.tile(v,(N,1)),axis=1)
    error=np.empty_like(mixed)
    ix=defaultdict(list)
    for i,r in enumerate(rows):
        ix[r[0]].append(i)
    for line,idx in ix.items():
        x,y=np.array(refs[line]).T
        X=np.column_stack([np.ones(len(x)),(x-x.min())/np.ptp(x)])
        inv=np.linalg.pinv(X)
        residual=y-X@(inv@y)
        sd=np.sqrt(residual@residual/(len(y)-2))
        errs=rng.normal(size=(N,len(y)))*sd@inv.T
        f=(np.array([rows[j][1] for j in idx])-x.min())/np.ptp(x)
        error[:,idx]=errs[:,0,None]+errs[:,1,None]*f
    return np.vstack([v,mixed,mixed-error])


def paired(vals,rows):
    lines=defaultdict(list)
    for i,(l,x,k,v,e) in enumerate(rows):
        lines[l].append(i)
    result=[]
    for l,g in sorted(lines.items()):
        if len(g)<2:
            continue
        g.sort(key=lambda i:rows[i][1])
        a,b=min(zip(g,g[1:]),key=lambda pair:rows[pair[1]][1]-rows[pair[0]][1])
        choices=[j for j,r in enumerate(rows) if r[0]!=l and r[2]==rows[b][2]]
        if len(choices)>=2:
            wrong=abs(vals[:,a,None]-vals[:,choices]).mean(axis=1)
            same=abs(vals[:,a]-vals[:,b])
            result.append(wrong-same)
    if result:
        return len(result),np.mean(result,axis=0)


def samples():
    meta=q.height.eligible()
    sheet={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["page"] in meta}
    data=q.positions()
    files=q.height.triples.paths([[(p,) for p in data]])
    assert set(files)==set(data)<=set(meta)
    rng=np.random.default_rng(517)
    for p,path in sorted(files.items()):
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        rows=q.offsets(arr,data[p],rng)
        refs={targets[0][0]:points for points,targets in data[p]}
        v=paired(simulate(refs,rows,rng),rows)
        if v:
            yield meta[p],sheet[p],*v


def output():
    data=list(samples())
    for writer in "123":
        sub=[(s,n,v) for h,s,n,v in data if h==writer]
        assert sum(n for s,n,v in sub)=={"1":33,"2":254,"3":261}[writer]
        sheets=sorted({s for s,n,v in sub})
        for skip in ["None"]+sheets:
            use=[(n,v) for s,n,v in sub if skip!=s]
            if not use:
                continue
            a=np.mean([v for _,v in use],axis=0)
            for label,sims in zip(("Exact","Estimated"),np.split(a[1:],2)):
                yield [writer,skip,label,len(use),sum(n for n,_ in use),a[0],sims.mean(),
                       *np.quantile(sims,[.025,.975]),sum(sims>=a[0]-1e-9)]


if __name__=="__main__":
    rows=[(j,x,2,j,0) for j in range(3) for x in [10,20]]
    refs={j:[(0,10),(15,13),(30,16)] for j in range(3)}
    a=simulate(refs,rows,np.random.default_rng(12))
    assert np.allclose(a[1:1+N],a[1+N:])
    n,gain=paired(a,rows)
    assert n==3 and np.isclose(gain[0],4/3)
    result=list(output())
    with (grid.ROOT/"meaning/round-ruler.tsv").open("w",encoding="utf8",newline="") as out:
        w=csv.writer(out,delimiter="\t",lineterminator="\n")
        w.writerow("hand skip rule pages lines advantage made low high asbig".split())
        for row in result:
            row=[round(float(x),5) if isinstance(x,float) else x for x in row]
            w.writerow(row)
            if row[1]=="None":
                print(*row)
    print(len(result),"rows")
