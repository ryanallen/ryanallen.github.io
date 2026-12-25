"""Measure candidate gaps between ink columns near the source word boundaries.

    python tools/room-slots.py sources/corpora
"""
import csv
import cv2
import grid
import importlib
import numpy as np
from statistics import mean
import random

last=importlib.import_module("room-last")
ink=last.ink
gb=importlib.import_module("gap-blind")
cv2.setNumThreads(1)


def gap(trace,center,width):
    # Look for the nearest clear run with writing on either side.
    a=np.flatnonzero(trace)
    pairs=[(abs((left+right)/2-center),int(right-left-1)) for left,right in zip(a,a[1:])
           if right-left>=3 and abs((left+right)/2-center)<=.5*width
           and max(center-left,right-center)<=1.1*width]
    if pairs:
        return min(pairs)[1]
    if any(a<center) and any(a>center):
        return 0
    return None


def view(image,center,y,width,threshold):
    x=round(center)
    a=x-round(1.4*width)
    b=x+round(1.4*width)
    if a<0 or b>=image.shape[1]:
        return None
    strip=image[round(y-.33*width):round(y+.57*width),a:b]
    if not strip.size:
        return None
    trace=(strip>threshold).sum(axis=0)>=max(3,round(.12*width))
    trace=trace & (np.convolve(trace.astype(int),[1,1,1],mode="same")>=2)
    return gap(trace,center-a,width)


def scan(k,coord):
    assert k in gb.allowed
    gray=cv2.imread(str(gb.files[k]),0)
    background=cv2.medianBlur(cv2.resize(gray,None,fx=.125,fy=.125,interpolation=cv2.INTER_AREA),31)
    bg=cv2.resize(background,(gray.shape[1],gray.shape[0]))
    marks=cv2.subtract(bg,cv2.GaussianBlur(gray,(0,0),1.2))
    marks[bg<=110]=0
    _,width=ink.rows(k,coord)
    for loc,parts in last.source(k,coord,True):
        n=len(parts)+1
        points=[]
        for j in (n-1,n-2):
            a,b=coord[loc,j],coord[loc,j+1]
            points.append(((a[2]+b[1])/2,(a[3]+b[3])/2))
        for level in (25,15):
            for shift in (0,1):
                gaps=[view(marks,x,y+shift*width,width,level) for x,y in points]
                yield [k,loc,level,shift,round(width,3),parts[-1],parts[-2],
                       *["Missing" if v is None else v for v in gaps]]


def control():
    rng=random.Random(311)
    for version in ("Same","Half"):
        for j in range(200):
            size=40
            a=rng.randint(5,25)
            b=a if version=="Same" else a//2
            results=[]
            for i,w in enumerate((b,a)):
                x=rng.randrange(2,5)
                left=80-w//2
                pos=np.arange(160)
                marks=(pos<left)|(pos>=left+w)
                marks&=(pos>20)&(pos<140)
                results.append(gap(marks,80+rng.randint(-x,x),size))
            assert results==[b,a]
            yield [version,j,25,0,size,a-6,a,*results]


def main():
    keys=ink.selected()&gb.allowed
    coord=ink.b.boxes(keys)
    rows=[r for k in sorted(keys) for r in scan(k,coord[k])]
    print(len(keys),len(rows))
    for level in (25,15):
        for shift in (0,1):
            base=[r for r in rows if r[2:4]==[level,shift]]
            part=[r for r in base if "Missing" not in r]
            bypage=[mean(r[7]-r[8] for r in part if r[0]==k)
                    for k in sorted({r[0] for r in part})]
            rng=np.random.default_rng(311)
            mixes=rng.choice([-1,1],size=(10000,len(bypage)))@np.array(bypage)
            print(level,shift,len(base),len(part),[round(mean(r[i] for r in part),3) for i in (7,8)],
                  [sum(np.sign(r[7]-r[8])==n for r in part) for n in (-1,0,1)],
                  len(bypage),round(mean(bypage),3),sum(x<0 for x in bypage),int(sum(mixes<=sum(bypage)+1e-8)))
    rows+=list(control())
    with (grid.ROOT/"meaning/room-slots.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line threshold below sign box previous last prior".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
