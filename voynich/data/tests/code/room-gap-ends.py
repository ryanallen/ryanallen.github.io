"""Find the gaps at word boundaries before measuring the spread of dark marks.

    python tools/room-gap-ends.py sources/corpora

English measurements require the CIIR research archive. See room-ink-ends.py.
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import re

src=importlib.import_module("room-ink-ends")
N=2000
settings=[(43,5,23),(31,5,23),(55,5,23),(43,9,23),(43,5,40)]


def span(patch,a,b,n,r):
    dark,light=np.percentile(patch,[5,80])
    if light-dark<35:
        return
    ink=patch<(light+dark)/2
    quiet=ink.sum(axis=0)<=1
    def gap(x):
        starts=np.flatnonzero(np.convolve(quiet[x-r:x+r+1].astype(int),np.ones(n),"valid")==n)
        if len(starts):
            return min(starts+x-r+n//2,key=lambda v:abs(v-x))
    l,u=gap(a),gap(b)
    if l is None or u is None or u-l<16:
        return
    xs=np.nonzero(ink[:,l:u])[1]
    if len(xs)<60 or np.ptp(xs)<10:
        return
    return u-l,np.percentile(xs,98)-np.percentile(xs,2)


def real(arr,box,h,r):
    word,a,b,c,d=box
    height,width=arr.shape
    x0,x1=round(a*width),round(b*width)
    y=round(c if d is None else (c+d)*height/2)
    top,bottom=y-h//2,y+h//2+1
    if d is not None:
        top,bottom=max(top,round(c*height)),min(bottom,round(d*height))
    if not (x0>=r and x1>x0+16 and x1+r<width and 0<=top<bottom<=height):
        return
    return arr[top:bottom,x0-r:x1+r+1],x1-x0

def marks(shape,length,rng):
    h,w=shape
    out=np.full(shape,220,dtype=np.uint8)
    left=(w-length)//2
    for a in range(0,length,10):
        top=int(rng.integers(0,h//3))
        bottom=int(rng.integers(2*h//3,h+1))
        out[top:bottom,max(0,a+left):max(0,min(a+5,length)+left)]=20
    for x in [left,left+length-3]:
        out[h//4:3*h//4,max(0,x):max(0,x+3)]=20
    return out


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
            if not 0<sum(k=="Inside" for k,b in g)<len(g):
                continue
            size=np.median([(b[2]-b[1])*arr.shape[1] for k,b in g])
            for h,n,r in settings:
                for model in ("Page","Fixed","Squeezed"):
                    items=[]
                    for k,b in g:
                        actual=real(arr,b,h,r)
                        if actual is None:
                            continue
                        patch,width=actual
                        if model!="Page":
                            length=round(size*(.90 if model=="Squeezed" and k=="Full" else 1))
                            patch=marks(patch.shape,length,rng)
                        v=span(patch,r,r+width,n,r)
                        if v is not None and v[1]>0:
                            items.append((k,np.log([width,*v])))
                    mid=[i for i,(k,x) in enumerate(items) if k=="Inside"]
                    if not 0<len(mid)<len(items):
                        continue
                    vals=np.array([x for k,x in items])
                    order=np.tile(np.arange(len(items)),(N+1,1))
                    order[1:]=rng.permuted(order[1:],axis=1)
                    base=vals[order[:,mid]].mean(axis=1)
                    for i,(k,x) in enumerate(items):
                        if k!="Inside":
                            data[h,n,r,model,k].append((p,vals[order[:,i]]-base))

    for (h,n,r,model,k),items in sorted(data.items()):
        vals=np.mean([x for p,x in items],axis=0)
        d=vals[:,2]
        row=[book,k,h,n,r,model,len(set(p for p,x in items)),len(items),
             *list(100*np.expm1(vals[0])),*list(100*np.expm1(np.quantile(d[1:],[.025,.5,.975]))),N,
             sum(d[1:]<=d[0]+1e-10),sum(abs(d[1:])>=abs(d[0])-1e-10)]
        yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def main():
    rng=np.random.default_rng(446)
    out=[]
    for book,func in (("Washington",src.english),("Voynich",src.voynich)):
        for row in compare(book,func,rng):
            out.append(row)
            if row[1]=="Full" and (row[2:5]==[43,5,23] or row[2:5]==[43,9,23] or row[5]=="Page"):
                print(*row)
    with (grid.ROOT/"meaning/room-gap-ends.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book group height gap reach test pages n box span ink low mid high tries below either".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
