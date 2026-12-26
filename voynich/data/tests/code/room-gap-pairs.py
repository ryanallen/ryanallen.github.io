"""Compare gap widths with and without matching the very same occurrences.

    python tools/room-gap-pairs.py sources/corpora

English measurements require the CIIR research archive. See room-ink-ends.py.
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import re

ends=importlib.import_module("room-gap-ends")
src=ends.src
N=2000

def marks(shape,length,gap,rng):
    h,w=shape
    out=np.full(shape,220,dtype=np.uint8)
    left=(w-length)//2
    for a in range(0,length,5+gap):
        top=int(rng.integers(0,h//3))
        bottom=int(rng.integers(2*h//3,h+1))
        out[top:bottom,max(0,a+left):max(0,min(a+5,length)+left)]=20
    for x in [left,left+length-3]:
        out[h//4:3*h//4,max(0,x):max(0,x+3)]=20
    return out



def paired(items,rng):
    five=[(k,x[0]) for k,x in items if x[0] is not None]
    nine=[(k,x[1]) for k,x in items if x[1] is not None]
    shared=[(k,x) for k,x in items if None not in x]
    common=any(k=="Inside" for k,v in shared)
    lost=[(k,x[0]) for k,x in items if x[0] is not None and
          (k=="Inside" or x[1] is None or not common)]
    for rule,group,vals in [(5,"Any",five),(9,"Any",nine),
                            (5,"Both",[(k,x[0]) for k,x in shared]),
                            (9,"Both",[(k,x[1]) for k,x in shared]),(5,"Lost",lost)]:
        inside=[i for i,(k,x) in enumerate(vals) if k=="Inside"]
        if not 0<len(inside)<len(vals):
            continue
        widths=np.log([x for k,x in vals])
        ids=np.tile(np.arange(len(vals)),(N+1,1))
        ids[1:]=rng.permuted(ids[1:],axis=1)
        base=widths[ids[:,inside]].mean(axis=1)
        for i,(k,x) in enumerate(vals):
            if k=="Full":
                yield rule,group,widths[ids[:,i]]-base

def compare(book,func,rng):
    data=defaultdict(list)
    for p,arr,rows in func():
        if not rows:
            continue
        limit=np.percentile([row[-1][2] for row in rows],90)-.05
        pool=defaultdict(list)
        for row in rows:
            for j,box in enumerate(row[1:],1):
                if re.fullmatch("[a-zA-Z]+",box[0]):
                    key="Inside" if j<len(row)-1 else "Full" if box[2]>=limit else "Short"
                    pool[box[0]].append((key,box))
        for g in pool.values():
            if not {"Inside","Full"}<={k for k,b in g}:
                continue
            size=np.median([(b[2]-b[1])*arr.shape[1] for k,b in g])
            for model,gap in [("Page",0)]+[(m,s) for m in ("Fixed","Squeezed") for s in (3,5,8,11)]:
                items=[]
                for k,b in g:
                    if k=="Short":
                        continue
                    actual=ends.real(arr,b,43,23)
                    if actual is None:
                        continue
                    patch,width=actual
                    if model!="Page":
                        length=round(size*(.90 if model=="Squeezed" and k=="Full" else 1))
                        patch=marks(patch.shape,length,gap,rng)
                    values=[]
                    for n in (5,9):
                        val=ends.span(patch,23,23+width,n,23)
                        values.append(val[1] if val and val[1]>0 else None)
                    items.append((k,values))
                for rule,group,change in paired(items,rng):
                    data[model,gap,group,rule].append((p,change))
    for (model,gap,group,rule),items in sorted(data.items()):
        d=np.mean([x for p,x in items],axis=0)
        row=[book,model,gap,group,rule,len(set(p for p,x in items)),len(items),
             100*np.expm1(d[0]),*list(100*np.expm1(np.quantile(d[1:],[.025,.5,.975]))),N,
             sum(d[1:]<=d[0]+1e-10),sum(abs(d[1:])>=abs(d[0])-1e-10)]
        yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def main():
    rng=np.random.default_rng(447)
    out=[]
    for book,func in (("Washington",src.english),("Voynich",src.voynich)):
        for row in compare(book,func,rng):
            out.append(row)
            if row[1]=="Page" or (book=="Voynich" and row[3]=="Both"):
                print(*row)
    with (grid.ROOT/"meaning/room-gap-pairs.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book test spacing group rule pages n ink low mid high tries below either".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
