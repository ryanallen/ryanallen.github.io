"""Inspect the fixed windows on the pages common to both word groups.

    python tools/stack-aim.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
from itertools import product
import numpy as np
from PIL import Image
import random

heights=importlib.import_module("stack-heights")
fixed=heights.fixed


def sample():
    data=fixed.cases()
    files=fixed.triples.paths(data.values())
    boxes=fixed.boxes.boxes(set(files)|{r[0] for r in fixed.light.ink.sample()})
    guides=heights.backtest.guides(boxes)
    groups=defaultdict(lambda:defaultdict(list))
    rng=random.Random(438)
    for p,path in files.items():
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        back=np.median([v for q,v in guides if q!=p])
        for (q,w),g in sorted(data.items()):
            if p!=q:
                continue
            cases=heights.measure(arr,boxes,g,back)
            # Only use a line if all of its occurrences can be placed.
            valid=[r for r in g if sum(c[0]==r[1] for c in cases)==sum(t[1]==r[1] for t in g)]
            pairs=[(a,b) for a in valid for b in valid if a[1]!=b[1] and "@152" in a[4] and "@152" not in b[4]]
            if pairs:
                groups[w in ("chedy","shedy")][p].extend(pairs)
    both=sorted(set(groups[True])&set(groups[False]))
    assert len(both)==12
    items=[]
    for p in both:
        for flag in (True,False):
            for q,l,j,w,u,_,y in rng.choice(groups[flag][p]):
                x=boxes[p][l,j][2]-55
                items.append((q,l,j,w,u,x,y))
    rng.shuffle(items)
    return items,files


def main():
    offsets=[[43,-46,68,-37],[8,1,35,11],[26,-4,49,1],[32,-6,59,1],[2,12,28,15],None,[8,-6,38,3],[4,-13,31,-6],[16,-9,43,-2],[11,-3,35,3],[4,-1,28,5],[10,1,33,8],[-4,-6,22,5],[11,-1,37,9],[15,5,39,13],[10,6,33,14],[10,2,37,7],[7,-4,31,2],[20,-2,44,1],[10,0,37,5],[14,-2,39,5],[22,0,45,2],[25,-2,46,6],[6,0,33,12],[7,-3,34,6],[-6,-7,24,-1],[5,2,32,5],[22,-1,46,6],[0,-14,30,-7],[6,2,29,10],[14,0,42,6],[4,-1,27,3],[0,-2,28,4],[1,-1,28,4],[6,4,31,11],[15,-34,38,-30],[8,-9,32,-4],[21,-8,46,3],[7,3,39,10],[15,4,36,18],[4,-4,30,4],[10,-6,38,4],[2,3,34,10],[11,-4,33,1],[37,-5,61,4],[21,-5,37,3],[9,-2,33,4],[-6,-33,21,-29]]
    data,files=sample()
    assert len(data)==len(offsets)
    out=[]
    groups=defaultdict(lambda:defaultdict(dict))
    for p in sorted({r[0] for r in data}):
        with Image.open(files[p]) as im:
            arr=np.asarray(im.convert("L"))
        for i,((q,l,j,w,u,x,y),shift) in enumerate(zip(data,offsets),1):
            if q!=p:
                continue
            kind="First two" if w in ("chedy","shedy") else "Others"
            row=[i,kind,l,j,u,x,y]
            if shift is None:
                out.append(row+["-"]*10)
                continue
            a,b,c,d=shift
            measures=[int(heights.backtest.areas(arr,x+z,y+t)) for z,t in [(0,0),(a,b),(c,d)]]
            groups[kind][p]["@152" in u]=np.array(measures)
            out.append(row+[x+a,y+b,x+c,y+d,int(a*a+b*b<c*c+d*d),
                            int(abs(a)<=17 and abs(b)<=21),int(abs(c)<=17 and abs(d)<=21),*measures])
    for label,group in groups.items():
        use=[r for r in out if r[1]==label and r[7]!="-"]
        print(label,len(use),np.sum([r[11:14] for r in use],axis=0))
        deltas=np.array([g[True]-g[False] for g in group.values() if len(g)==2])
        swaps=np.array(list(product([-1,1],repeat=len(deltas))))
        for name,v in zip(("Fixed","Marked","Final"),deltas.T):
            mix=swaps@v
            print(name,len(v),v.mean(),sum(v<0),sum(v==0),sum(mix<=v.sum()),sum(abs(mix)>=abs(v.sum())),len(swaps))
    with (grid.ROOT/"meaning/stack-aim.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("id sample line j word x y dx dy yx yy closer din yin fixed marked last".split())
        w.writerows(sorted(out))


if __name__=="__main__":
    main()
