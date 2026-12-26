"""Find holes inside loops without using the letter to choose a center.

    python tools/labels-holes.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
from itertools import product
import numpy as np
from scipy import ndimage
from PIL import Image

move=importlib.import_module("labels-move")
auto=move.auto
cards=auto.cards


def holes(v):
    mid=np.mean(np.percentile(v,[10,90]))
    mask,n=ndimage.label(v>=mid)
    out=[]
    for i,(ys,xs) in enumerate(ndimage.find_objects(mask),1):
        if ys.start==0 or xs.start==0 or ys.stop==len(v) or xs.stop==v.shape[1]:
            continue
        if not all(5<=s.stop-s.start<=30 for s in (ys,xs)):
            continue
        y,x=np.nonzero(mask[ys,xs]==i)
        if 18<=len(x)<=500:
            a=x.mean()+xs.start-60
            b=y.mean()+ys.start-40
            if a*a+b*b<=32**2:
                out.append((a*a+b*b,round(a),round(b)))
    return sorted(out)


def sample(orig,marks,rng):
    pos={(p,l,j):(x+10,y+7) for k,p,l,j,w,x,y in orig}
    paths=auto.paths(orig)
    groups=defaultdict(list)
    for row in marks:
        groups[row[1]].append(row)
    for p,rows in groups.items():
        with Image.open(paths[p]) as im:
            arr=np.asarray(im.convert("L"))
        for k,p,l,j,w,x,y in rows:
            a,b=pos[p,l,j]
            paper=arr[b-40:b+41,a-60:a+61]
            assert paper.shape==(81,121)
            h,t=np.mgrid[-40:41,-60:61]
            rx,ry=rng.integers(9,15,2)
            u=(t+a-x)**2
            v=(h+b-y)**2
            ring=np.where((u/rx**2+v/ry**2<=1)&(u/(rx-4)**2+v/(ry-4)**2>=1),0,255)
            for name,patch in [("Ink",paper),("Ring",ring)]:
                found=holes(patch)
                if not found:
                    yield name,k,w[1],0,False,False,(None,None)
                    continue
                _,dx,dy=found[0]
                gap=abs(a+dx-x),abs(b+dy-y)
                tilt=move.tilts(arr,a+dx,b+dy) if name=="Ink" else move.tilts(patch,60+dx,40+dy)
                yield name,k,w[1],len(found),max(gap)<=5,gap[0]>19 or gap[1]>7,tilt


def main():
    rng=np.random.default_rng(425)
    rows=[]
    for label,orig,marked in [("Earlier",cards.choose(),list(dict.fromkeys(cards.deck()))),
                              ("Fresh",auto.fresh(),move.center.fresh())]:
        raw=list(sample(orig,marked,rng))
        for kind in ("Ink","Ring"):
            groups=defaultdict(dict)
            items=[r for r in raw if r[0]==kind]
            for _,k,c,n,close,out,tilt in items:
                groups[k][c]=tilt
            nums=[len(items),sum(r[3]==0 for r in items),sum(r[3]>1 for r in items),
                  sum(r[4] for r in items),sum(r[5] for r in items)]
            for j,method in enumerate(("Center","Five heights")):
                v=np.array([d["a"][j]-d["o"][j] for d in groups.values() if None not in (d["a"][j],d["o"][j])])
                totals=np.array(list(product([-1,1],repeat=len(v))))@v
                row=[label,kind,*nums,method,len(v),sum(v>0),sum(v==0),round(float(v.mean()),6) if len(v) else "-",
                     len(totals),sum(totals>=v.sum()-1e-9),sum(abs(totals)>=abs(v.sum())-1e-9)]
                rows.append(row)
                print(*row)
    with (grid.ROOT/"meaning/labels-holes.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group source total none several close out test pairs plus ties diff swaps above either".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
