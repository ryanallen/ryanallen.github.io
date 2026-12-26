"""Equalize the opportunities to repeat six signs at the two distances.

    python tools/stack-rare.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

side=importlib.import_module("stack-side")
N=2000


def missing(rows,keys):
    for i,b in enumerate(rows):
        if b is None:
            continue
        for j in range(max(0,i-5),i):
            a=rows[j]
            if a is None or not 1<abs(a[0]-b[0])<=3:
                continue
            for r,first,x,y in a[1]:
                for w,start,u,z in b[1]:
                    if not first and not start and y<z and w==r:
                        yield [keys[j],keys[i],i-j," ".join(map(str,w)),round(abs(a[0]-b[0]),4),round(abs(x-u),4)]


def books():
    for label,rows,keys in side.span.original(named=True):
        misses=list(missing(rows,keys)) if label=="Voynich A" else []
        name,data,k=next(side.other(lambda:[(label,rows)]))
        yield name,side.page(data,k),misses
    for label,rows,k in side.other(side.span.invented):
        if label in ("German","Random letters","Copy from above"):
            yield label,side.page(rows,k),[]


def equal(rng,values,m,sparse):
    totals=np.zeros((2,N),dtype=int)
    ties=np.zeros(N,dtype=int)
    forced=0
    for (a,n,b,k),size in zip(values,m):
        if sparse:
            x,y=rng.binomial(size,1/625,(2,N))
        else:
            x=rng.hypergeometric(a,n-a,size,N)
            y=rng.hypergeometric(b,k-b,size,N)
            forced+=int(max(0,size-n+a)==min(a,size)==max(0,size-k+b)==min(b,size))
        totals[0]+=x
        totals[1]+=y
        ties+=x==y
    rates=totals*10000/m.sum()
    diff=rates[0]-rates[1]
    return [m.sum(),"-" if sparse else forced,ties.mean(),*rates.mean(axis=1),
            *np.quantile(diff,[.025,.975]),int(sum(diff>0)),int(sum(diff==0))]


def main():
    original={(r["book"],int(r["limit"]),r["distance"]):[int(r[k]) for k in ("matches","places")]
              for r in grid.read_tsv(grid.ROOT/"meaning/stack-side.tsv")}
    rng=np.random.default_rng(325)
    lost=[]
    books_data=defaultdict(list)
    for label,data,miss in books():
        lost.extend(miss)
        books_data[label].append([[v for d in ("Adjacent","Two to five")
                                   for v in (data[cut,d][2],data[cut,d][1])] for cut in (1,3)])
    assert len(lost)==8 and sum(r[2]==1 for r in lost)==4
    print(*lost,sep="\n")
    output=[]
    for label,groups in books_data.items():
        pages=np.array(groups)
        for idx,limit in enumerate((1,3)):
            assert list(pages[:,idx].sum(axis=0))==sum((original[label,limit,d] for d in ("Adjacent","Two to five")),[])
            for title,basis in (("Available",idx),("Same",0)):
                eligible=pages[:,basis,[1,3]].min(axis=1)>0
                keep=pages[eligible,idx,:]
                sizes=pages[eligible,basis,:][:,[1,3]].min(axis=1)
                if not len(keep):
                    continue
                for sparse in ([False,True] if label=="Voynich A" else [False]):
                    v=equal(rng,keep,sizes,sparse)
                    row=["Sparse draws" if sparse else label,limit,title,len(keep),*(["-"]*4 if sparse else keep.sum(axis=0)),*v]
                    row=[round(float(a),4) if isinstance(a,float) else a for a in row]
                    print(*row)
                    output.append(row+["-"]*6)
    output.extend([["Voynich A",3,"Excluded"]+["-"]*14+r for r in lost])
    with (grid.ROOT/"meaning/stack-rare.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book limit which pages near n far m take forced tied a b lo hi wins ties upper lower apart repeat diff offset".split())
        for row in output:
            assert len(row)==23
            w.writerow(row)
    print(len(output))


if __name__=="__main__":
    main()
