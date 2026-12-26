"""Compare enclosed light on other examples of the two forms.

    python tools/stack-light.py sources/corpora
"""
import csv
import grid
import importlib
from itertools import combinations
import numpy as np
from PIL import Image
import random

ink=importlib.import_module("stack-ink")
triples=ink.triples


def sample():
    rng=random.Random(434)
    used=set(ink.sample())
    pairs=[]
    for p,groups in sorted(triples.candidates().items()):
        pool=sorted({r for g in groups for r in g}-used)
        choices=[(a,b) for a,b in combinations(pool,2) if a[3]==b[3] and a[4]!=b[4] and a[1]!=b[1]]
        if choices:
            pairs.extend(rng.choice(choices))
    assert not set(pairs)&used
    rng.shuffle(pairs)
    return pairs


def main():
    data=sample()
    offsets=[[3,-9],[-3,-2],[13,-2],[6,-6],None,[3,-4],[-5,-4],[19,26],[-10,-3],[9,3],[-1,-3],[-2,-4],[6,-5],[8,-3],[-2,-3],[12,-8],[-10,5],[7,-8],[51,1],[2,-2],[4,-2],[27,-47],[-7,0],[-8,3],[-1,7],[7,-30],[4,0],[-4,-40]]
    assert len(data)==len(offsets)
    paths=triples.paths([data])
    groups={}
    rows=[]
    for p,path in paths.items():
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        groups[p]={}
        for i,((q,l,j,w,u,x,y),shift) in enumerate(zip(data,offsets),1):
            if p!=q:
                continue
            if shift is None:
                rows.append([i,l,j,u,x,y,"-","-",*(["-"]*6)])
                continue
            a,b=shift
            areas=[int(ink.measure(arr,x+h,y+k)[1]) for h,k in [(a,b),(a-2,b),(a+2,b),(a,b-2),(a,b+2),(0,0)]]
            groups[p]["@152" in u]=np.array(areas)
            rows.append([i,l,j,u,x,y,x+a,y+b,*areas])
    diffs=np.array([t[True]-t[False] for t in groups.values() if len(t)==2])
    signs=np.where((np.arange(2**len(diffs))[:,None]>>np.arange(len(diffs)))&1,1,-1)
    for obs in diffs.T:
        sums=signs@obs
        print(len(obs),sum(obs<0),sum(obs==0),obs.mean(),sum(sums<=obs.sum()),sum(abs(sums)>=abs(obs.sum())),len(signs))
    print(diffs[:,0])
    with (grid.ROOT/"meaning/stack-light.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("number line word reading boxX boxY x y area left right up down auto".split())
        w.writerows(sorted(rows))


if __name__=="__main__":
    main()
