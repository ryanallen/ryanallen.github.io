"""Measure the right edge of the loop inside the marked windows.

    python tools/labels-slope.py sources/corpora
"""
from itertools import product
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

cards=importlib.import_module("labels-before-l")
prior=importlib.import_module("labels-loop")
offsets=[(0,0),(-2,0),(2,0),(0,-2),(0,2)]


def patch(im,x,y):
    v=im[y-7:y+8,x-16:x+17]
    assert v.shape==(15,33)
    cutoff=np.percentile(v,[10,90]).mean()
    points=[]
    for i,row in enumerate(v[1:-1]):
        hits=np.flatnonzero(row<cutoff)
        if len(hits)>=2:
            points.append([i,hits[-1],hits[-1]-hits[0]+1])
    if len(points)<7:
        return None
    h,r,w=np.array(points).T
    h=h-h.mean()
    return np.array([h@r/(h@h),np.median(w)])


def cases():
    files=cards.paths()
    data=defaultdict(list)
    for k,p,l,j,w,x,y in dict.fromkeys(cards.deck()):
        data[p].append((k,l,j,w,x,y))
    for p,rows in data.items():
        with Image.open(files[p]) as im:
            arr=np.asarray(im.convert("L"))
            for k,l,j,w,x,y in rows:
                yield k,l,j,w,x,y,[patch(arr,x+a,y+b) for a,b in offsets]


def compare(label,idx,group):
    good={k:v for k,v in group.items() if v["a"] is not None and v["o"] is not None}
    delta=np.array([v["a"]-v["o"] for v in good.values()])
    signs=np.array(list(product([-1,1],repeat=len(delta))))
    rows=[]
    for j,what in enumerate(("Slope","Width")):
        v=delta[:,j]
        total=signs@v
        row=[label,*offsets[idx],what,len(v),v.mean(),sum(v>0),sum(v==0),len(signs),
             sum(total>=v.sum()-1e-9),sum(abs(total)>=abs(v.sum())-1e-9)]
        rows.append(row+["-"]*7)
        print(*row)
    return rows


def main():
    groups=[defaultdict(dict) for o in offsets]
    noise=defaultdict(dict)
    rng=np.random.default_rng(415)
    rows=[]
    def show(label,k,l,j,w,x,y,v):
        slope,width=["-","-"] if v is None else v
        rows.append([label,0,0,"Card",*(["-"]*7),k,l,j,w,x,y,slope,width])

    for k,l,j,w,x,y,measures in cases():
        for group,v in zip(groups,measures):
            group[k][w[1]]=v
        noise[k][w[1]]=patch(rng.random((15,33)),16,7)
        show("Pairs",k,l,j,w,x,y,measures[0])
    results=[]
    for i,g in enumerate(groups):
        results.extend(compare("Pairs",i,g))
    results.extend(compare("Noise",0,noise))
    for r in results:
        r.append("-")
    sample=list(dict.fromkeys(prior.deck()))
    with Image.open(prior.path) as im:
        arr=np.asarray(im.convert("L"))
        for l,j,w,x,y in sample:
            v=patch(arr,x,y)
            if (l,j)==(14,9):
                w="dal or dol"
            print(l,j,w,v)
            show("f84v","-",f"f84v.{l}",j,w,x,y,v)
    with (grid.ROOT/"meaning/labels-slope.tsv").open("w",encoding="utf8",newline="") as f:
        out=csv.writer(f,delimiter="\t",lineterminator="\n")
        out.writerow("sample dx dy metric n diff plus ties swaps high either pair line number word x y slope width".split())
        for row in results+rows:
            assert len(row)==19
            out.writerow([round(v,6) if isinstance(v,float) else v for v in row])
    print(len(results+rows))


if __name__=="__main__":
    main()
