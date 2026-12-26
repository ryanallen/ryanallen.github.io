"""What does a small gap in the ink cost a search for a loop?

python tools/labels-bridge.py sources/corpora
"""
from collections import Counter
import csv
import grid
import importlib
import numpy as np
from scipy import ndimage

hand=importlib.import_module("labels-open")
holes=importlib.import_module("labels-holes")


def locate(im,x,y,r):
    if r:
        mid=np.mean(np.percentile(im,[10,90]))
        ink=im<mid
        a,b=np.mgrid[-r:r+1,-r:r+1]
        closed=ndimage.binary_closing(ink,a*a+b*b<=r*r)
        im=np.where(ink|closed,0,255)
        assert np.mean(np.percentile(im,[10,90]))>0
    found=holes.holes(im)
    if not found:
        return "Miss"
    _,a,b=found[0]
    return "Close" if max(abs(x-a),abs(y-b))<=5 else "Off"


def controls():
    u,v=np.meshgrid(np.arange(-60,61),np.arange(-40,41))
    for radius in [10,12,13]:
        def ring(h):
            return ((h*h+v*v)<=radius**2)&((h*h+v*v)>=(radius-3)**2)
        for shift in [-9,0,9]:
            for gap in [0,3,7]:
                for direction,(a,b) in enumerate(((u-shift,v),(u-shift,-v),(v,u-shift),(v,shift-u))):
                    if not gap and direction:
                        continue
                    mid=ring(u-shift)
                    if gap:
                        mid&=~((abs(a)<=gap//2)&(b>0))
                    for row in [False,True]:
                        ink=mid.copy()
                        if row:
                            ink|=ring(u-shift+31)|ring(u-shift-31)
                        yield "Row" if row else "Ring",str(gap),np.where(ink,0,255),shift,0


def results():
    groups=Counter()
    def count(source,kind,patch,x,y):
        base=locate(patch,x,y,0)
        for r in [0,1,2,3]:
            result=locate(patch,x,y,r)
            groups[source,kind,r,base,result]+=1
        return base
    for args in controls():
        count(*args)
    cases=hand.examples()
    first=[r for r in grid.read_tsv(grid.ROOT/"meaning/labels-open.tsv") if r["earlier"]=="-" and r["line"]!="Circle"]
    assert len(first)==46
    for row in first:
        i=hand.deck()[int(row["card"])-1]
        line,n,w,x,y,patch,_=cases[i]
        assert [row["line"],row["position"],row["word"]]==[line,n,w]
        base=count("Photo",row["call"],patch,x,y)
        assert base==row["search"]
    for source,kind,r in sorted({k[:3] for k in groups}):
        base=now=won=lost=total=miss=0
        for (s,k,d,a,b),n in groups.items():
            if (s,k,d)!=(source,kind,r):
                continue
            total+=n
            base+=n*(a=="Close")
            now+=n*(b=="Close")
            won+=n*(a!="Close" and b=="Close")
            lost+=n*(a=="Close" and b!="Close")
            miss+=n*(b=="Miss")
        assert now==base+won-lost
        yield [source,kind,r,total,base,now,won,lost,miss,total-miss-now]


if __name__=="__main__":
    rows=list(results())
    with (grid.ROOT/"meaning/labels-bridge.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source kind radius total base now gained lost missing off".split())
        for row in rows:
            print(*row)
            wr.writerow(row)
