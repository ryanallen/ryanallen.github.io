"""Compare near and farther line matches using pages with both comparisons.

    python tools/stack-pages.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

side=importlib.import_module("stack-side")


def stats(values):
    near,adj,far,more=np.moveaxis(values,-1,0)
    first=10000*near/adj
    second=10000*far/more
    return first,second,first-second


def scores(rows):
    x=np.array(rows,dtype=float)
    keep=x[(x[:,1]>0)&(x[:,3]>0)]
    n=len(keep)
    if not n:
        return
    rng=np.random.default_rng(324)
    totals=np.array(stats(keep.sum(axis=0)))
    individual=np.array(stats(keep)).T
    draws=[]
    for _ in range(40):
        sample=rng.integers(0,n,size=(50,n))
        pooled=stats(keep[sample].sum(axis=1))[-1]
        equal=individual[sample,2].mean(axis=1)
        draws.append(np.stack([pooled,equal]))
    sims=np.concatenate(draws,axis=1)
    for method,point,dist in zip(("Places","Pages"),(totals,individual.mean(axis=0)),sims):
        lo,hi=np.quantile(dist,[.025,.975])
        yield [method,len(rows),n,int(sum(individual[:,2]>0)),int(sum(individual[:,2]<0)),
               *[round(float(v),3) for v in (*point,lo,hi)]]


def main():
    prev={(r["book"],int(r["limit"]),r["distance"]):[int(r[k]) for k in ("matches","places")]
          for r in grid.read_tsv(grid.ROOT/"meaning/stack-side.tsv")}
    output=[]
    for batch in (side.copies(),side.other(side.span.invented),side.other(side.span.original)):
        books=defaultdict(list)
        for label,rows,known in batch:
            data=side.page(rows,known)
            for limit in (1,3):
                books[label,limit].append([v for d in ("Adjacent","Two to five") for v in
                                           (data[limit,d][2],data[limit,d][1])])
        for (label,limit),rows in sorted(books.items()):
            assert list(map(sum,zip(*rows)))==sum((prev[label,limit,d] for d in ("Adjacent","Two to five")),[])
            for row in scores(rows):
                output.append([label,limit,*row])
                if label.startswith("Voynich") or limit==3 and label in ("German","Independent","Shared choice","One word over"):
                    print(*output[-1],flush=True)
    with (grid.ROOT/"meaning/stack-pages.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book limit weight pages used higher lower next farther diff low high".split())
        w.writerows(output)
    print(len(output))


if __name__=="__main__":
    main()
