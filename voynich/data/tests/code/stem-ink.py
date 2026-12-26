"""Measure the spread of dark pixels in boxes either side of a stem."""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

stems=importlib.import_module("stem-words")
labels=["Box","35 / 2","35 / 10","50 / 2","50 / 10"]


def spans():
    sheets,widths,lines,plain,clean=stems.layout()
    points=defaultdict(list)
    for key,(w,n,v) in clean.items():
        p=lines[key[0]][0]
        points[p].append((key,w,v))
    refs=defaultdict(list)
    data={}
    for p,rows in sorted(points.items()):
        with Image.open(stems.photo(p)[0]) as im:
            assert im.width==widths[p]
            for key,w,v in rows:
                x,y,u,t=map(int,stems.boxes[key][2:6])
                if not (0<=x<u<=im.width and 0<=y<t<=im.height):
                    continue
                crop=np.asarray(im.crop((x,y,u,t)).convert("L"))
                lo,hi=np.percentile(crop,[5,90])
                values=[v]
                for level in [.35,.50]:
                    idx=np.nonzero(crop<lo+level*(hi-lo))[1]
                    if len(idx)<24:
                        break
                    a,b,c,d=np.percentile(idx,[2,10,90,98])
                    if b>=c:
                        break
                    values.extend([(d-a+1)/im.width,(c-b+1)/im.width])
                if len(values)!=len(labels):
                    continue
                refs[w].append((sheets[p],values))
                data[key]=(sheets[p],w,np.array(values))
    print("Usable",len(data),len(clean))
    scores={}
    for key,(sheet,w,values) in data.items():
        other=[v for s,v in refs[w] if s!=sheet]
        if other:
            scores[key]=100*(values/np.mean(other,axis=0)-1)
    return sheets,lines,plain,scores


def results():
    sheets,lines,plain,scores=spans()
    marked=defaultdict(set)
    sample=[]
    for (p,l,k,x,y,gap,n),m in zip(stems.cards(),stems.marks):
        marked[l].update([k,k+1])
        if m=="s" and 1<k<n-1:
            sample.append((p,l,k,n))

    def compare(l,k,j):
        interior=[scores[l,i] for i in range(2,lines[l][1])
                  if i not in (k,k+1) and i not in marked[l] and (l,i) in scores]
        if (l,j) in scores and interior:
            return scores[l,j]-np.mean(interior,axis=0)
        return None

    rng=np.random.default_rng(529)
    for group in ("53r","Others"):
        for place in ("Before","After"):
            kept=defaultdict(list)
            for p,l,k,n in sample:
                if (p=="f53r")!=(group=="53r"):
                    continue
                j=k+int(place=="After")
                obs=compare(l,k,j)
                if obs is None:
                    continue
                pool=[compare(t,k,j) for t in plain[n] if sheets[lines[t][0]]!=sheets[p]]
                other=[r for r in pool if r is not None]
                if other:
                    kept[p].append(obs-np.mean(other,axis=0))
            if not kept:
                continue
            means=np.array([np.mean(v,axis=0) for v in kept.values()])
            total=sum(map(len,kept.values()))
            print(group,place,sorted(kept))
            if len(means)>1:
                trials=rng.choice([-1,1],size=(10000,len(means)))@means/len(means)
                leave=(means.sum(axis=0)-means)/(len(means)-1)
            for i,label in enumerate(labels):
                value=means[:,i].mean()
                checks=["-"]*3 if len(means)==1 else [
                    leave[:,i].min(),leave[:,i].max(),sum(abs(trials[:,i])>=abs(value)-1e-8)]
                yield [group,place,label,total,len(kept),sum(means[:,i]>0),value,*checks]


if __name__=="__main__":
    data=list(results())
    with (grid.ROOT/"meaning/stem-ink.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("group side measure words pages wider extra low high either".split())
        for r in data:
            row=[round(float(v),5) if isinstance(v,float) else v for v in r]
            wr.writerow(row)
            print(*row)
