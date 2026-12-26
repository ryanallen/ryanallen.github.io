"""Retry only when no loop was found, keeping the original search area."""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from scipy import ndimage

bridge=importlib.import_module("labels-bridge")
hand=bridge.hand
guesses=[("Center",0,0),("Left",-4,0),("Right",4,0),("Up",0,-4),("Down",0,4)]


def locate(im,x,y):
    base=bridge.holes.holes(im)
    found=base
    radius=0
    ink=im<np.mean(np.percentile(im,[10,90]))
    for r in [1,2,3]:
        if found:
            break
        a,b=np.mgrid[-r:r+1,-r:r+1]
        closed=ndimage.binary_closing(ink,a*a+b*b<=r*r)
        found=bridge.holes.holes(np.where(ink|closed,0,255))
        radius=r
    if not found:
        radius=4
    def score(options,h,v):
        if not options:
            return "Miss"
        _,i,j=min(options,key=lambda t:t[0]-2*(t[1]*h+t[2]*v))
        return "Close" if max(abs(x-i),abs(y-j))<=5 else "Off"
    for label,h,v in guesses:
        before,after=score(base,h,v),score(found,h,v)
        if label=="Center":
            assert before==bridge.locate(im,x,y,0)
            assert after==bridge.locate(im,x,y,min(radius,3))
        yield label,before,after,radius


def rows():
    groups=defaultdict(list)
    def add(source,kind,patch,x,y):
        counts=[]
        for label,before,after,r in locate(patch,x,y):
            counts.append([before=="Close",after=="Close",after=="Miss",after=="Off",
                           *[r==d and after=="Close" for d in [1,2,3]],before=="Miss" and after=="Off"])
            groups[source,kind,label].append(counts[-1])
        a,b=np.array(counts).sum(axis=0)[:2]
        return a,b
    for args in bridge.controls():
        add(*args)
    data=hand.examples()
    for i in range(46):
        line,n,w,x,y,im,_=data[i]
        a,b=add("Photo","All",im,x,y)
        assert a==b or (a==0 and b>0)
        if a!=b:
            print(line,n,w,a,b)
    for (source,kind,label),values in groups.items():
        yield [source,kind,label,len(values),*np.sum(values,axis=0)]


if __name__=="__main__":
    with (grid.ROOT/"meaning/labels-retry.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source kind position total base now missing off one two three errors".split())
        for row in rows():
            if row[0]=="Photo" or row[2]=="Center":
                print(*row)
            wr.writerow(row)
