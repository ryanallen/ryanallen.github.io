"""Compare the left edge, middle and right edge as guides to a loop.

    python tools/labels-edges.py sources/corpora
"""
import csv
import grid
import importlib
from collections import defaultdict
from itertools import product
import numpy as np
from PIL import Image

centers=importlib.import_module("labels-centers")
cards=centers.cards


def measurements(sample):
    paths=centers.auto.paths(sample)
    boxes=cards.boxes.boxes(paths)
    groups=defaultdict(list)
    for row in sample:
        groups[row[1]].append(row)
    result=[]
    for p,items in groups.items():
        with Image.open(paths[p]) as im:
            arr=np.asarray(im.convert("L"))
        for k,p,l,j,w,x,y in items:
            word,a,b,height=boxes[p][l,j]
            assert word==w
            h=round(height)
            m=round((a+b)/2)
            window=arr[h-30:h+31,a:b]
            black=window<np.percentile(window,[10,90]).mean()
            col=np.nonzero(black)[1]+a
            left,right=np.percentile(col,[2,98])
            result.append((k,p,x-m,y-h,left-m,right-m))
    return sorted(result)


def run(raw):
    pair,page,x,y,left,right=map(np.array,zip(*raw))
    assert (pair[::2]==pair[1::2]).all() and (page[::2]==page[1::2]).all()
    mask=np.array(list(product([False,True],repeat=len(raw)//2))).repeat(2,axis=1)
    parent=np.arange(len(raw))
    indices=np.where(mask,parent^1,parent)
    for name,actual in (("Marked",x),("Reflected",-x)):
        target=actual[indices]
        vertical=y[indices]
        for label,anchor in (("Box",0*x),("Left",left),("Right",right)):
            dist=target-anchor
            pred=np.zeros_like(target,dtype=float)
            height=np.zeros_like(target,dtype=float)
            for p in sorted(set(page)):
                use=page==p
                pred[:,use]=np.median(dist[:,~use],axis=1)[:,None]+anchor[use]
                height[:,use]=np.median(vertical[:,~use],axis=1)[:,None]
            dx=abs(np.rint(pred)-target)
            dy=abs(np.rint(height)-vertical)
            err=dx.mean(axis=1)
            both=((dx<=5)&(dy<=5)).sum(axis=1)
            yield [name,label,len(x),err[0],np.median(dx[0]),sum(dx[0]<=5),both[0],
                   len(indices),np.median(err),sum(err<=err[0]+1e-9),sum(both>=both[0])]


def main():
    rows=[]
    for name,sample in [("Earlier",list(dict.fromkeys(cards.deck()))),("Fresh",centers.fresh())]:
        for row in run(measurements(sample)):
            rows.append([name,*[round(float(x),6) if isinstance(x,float) else x for x in row]])
            print(*rows[-1])
    with (grid.ROOT/"meaning/labels-edges.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sample target guide words mean middle close both swaps usual below above".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
