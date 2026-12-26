"""Compare the loop tilts after moving the marked centers.

    python tools/labels-move.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from collections import defaultdict
from itertools import product
from PIL import Image

center=importlib.import_module("labels-centers")
auto=center.auto
cards=auto.cards


def tilts(im,x,y):
    narrow=auto.prior.patch(im,x,y)
    values=[auto.patch(im,x,y+i) for i in (-4,-2,0,2,4)]
    v=[r[0] for r in values if r is not None]
    return narrow[0] if narrow is not None else None,np.median(v) if len(v)>=3 else None


def variants(orig,sample):
    base={(p,l,j):np.array([x+10,y+7]) for k,p,l,j,w,x,y in orig}
    moves={(p,k,w[1]):np.array([x,y])-base[p,l,j] for k,p,l,j,w,x,y in sample}
    paths=auto.paths(sample)
    groups=defaultdict(list)
    for row in sample:
        groups[row[1]].append(row)
    for p,v in groups.items():
        guess=np.rint(np.median([xy for (q,k,c),xy in moves.items() if q!=p],axis=0)).astype(int)
        with Image.open(paths[p]) as im:
            arr=np.asarray(im.convert("L"))
        for k,p,l,j,w,x,y in v:
            home=base[p,l,j]
            c=w[1]
            yield "Shift",k,c,moves[p,k,c]
            for a,b in auto.prior.offsets:
                yield f"Move {a}, {b}",k,c,tilts(arr,x+a,y+b)
            yield "Other pages",k,c,tilts(arr,*(home+guess))
            yield "Partner",k,c,tilts(arr,*(home+moves[p,k,"o" if c=="a" else "a"]))


def main():
    rows=[]
    for label,orig,sample in [("Earlier",cards.choose(),list(dict.fromkeys(cards.deck()))),
                              ("Fresh",auto.fresh(),center.fresh())]:
        data=defaultdict(lambda:defaultdict(dict))
        for name,k,c,val in variants(orig,sample):
            data[name][k][c]=val
        for name,group in data.items():
            for j,measure in enumerate(("Across","Down") if name=="Shift" else ("Center","Five heights")):
                v=np.array([d["a"][j]-d["o"][j] for d in group.values() if None not in (d["a"][j],d["o"][j])])
                totals=np.array(list(product([-1,1],repeat=len(v))))@v
                row=[label,name,measure,len(v),sum(v>0),sum(v==0),round(float(v.mean()),6),
                     len(totals),sum(totals>=v.sum()-1e-9),sum(abs(totals)>=abs(v.sum())-1e-9)]
                rows.append(row)
                print(*row)
    with (grid.ROOT/"meaning/labels-move.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sample method measure pairs plus ties diff swaps above either".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
