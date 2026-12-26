"""Measure the penultimate sign in the triples and trade the marks within each page.

    python tools/stack-ink.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image
from scipy import ndimage
import random

triples=importlib.import_module("stack-triples")


def sample():
    data=triples.deck()
    groups={}
    for t in data:
        groups.setdefault(t[0][0],t)
    items=[r for group in groups.values() for r in group]
    random.Random(433).shuffle(items)
    return items


def measure(arr,x,y):
    patch=arr[y-21:y+22,x-17:x+18]
    assert patch.shape==(43,35)
    ink=patch<np.mean(np.percentile(patch,[10,90]))
    labels,n=ndimage.label(~ink)
    sizes=[]
    for i,(r,c) in enumerate(ndimage.find_objects(labels),1):
        if min(r.start,c.start)==0 or r.stop==43 or c.stop==35:
            continue
        area=(labels[r,c]==i).sum()
        if area>=5:
            sizes.append(area)
    width=np.ptp(np.percentile(np.nonzero(ink)[1],[2,98]))
    return np.array([len(sizes),sum(sizes),ink.mean(),width])


def differences(groups):
    rng=np.random.default_rng(433)
    actual=[]
    for g in groups.values():
        if len(g)!=3:
            continue
        flag,v=zip(*g)
        assert sum(flag) in (1,2)
        idx=np.tile(flag,(10001,1))
        idx[1:]=rng.permuted(idx[1:],axis=1)
        actual.append(idx@np.array(v)/sum(flag)-(1-idx)@np.array(v)/(3-sum(flag)))
    return np.array(actual)


def main():
    data=sample()
    offsets=[[8,-8],[2,5],[4,-3],[6,-4],[7,-5],[7,5],[-6,-37],None,[-2,-3],[10,-4],[7,-4],[-2,-6],[-6,4],[1,0],[-10,0],[7,1],[-18,-2],[-2,-4],[-3,5],[7,0],[29,-44],[11,-8],[1,-5],[2,-9],[10,-6],[7,0],[9,-2],[-12,5],[6,-3],[0,-6],[-4,-3],[-5,-2],[0,-6],[-12,-4],[-13,-3],[-1,-3],[2,-26],[6,-6],[-4,-6],[7,-1],[-2,-6],[14,0],[0,-1],[-4,1],[67,3],[-2,-2],[-1,-8],[7,-6],[7,-10],[0,-2],[4,0],[-2,-7],[-7,-2],[8,-5],[6,-4],[12,-1],[10,17],[1,-4],[-3,0],[3,4],[5,-4],[11,22],[6,0]]
    files=triples.paths(triples.deck())
    groups=defaultdict(list)
    rows=[]
    assert len(data)==len(offsets)
    for p,path in files.items():
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        for i,((page,l,j,w,u,x,y),offset) in enumerate(zip(data,offsets),1):
            if page!=p:
                continue
            if offset is None:
                print("skip",l,j)
                rows.append([i,l,j,u]+["-"]*6)
                continue
            a,b=offset
            score=measure(arr,x+a,y+b)
            rows.append([i,l,j,u,x+a,y+b,*np.round(score,6)])
            groups[p].append((int("@152" in u),score))
    d=differences(groups)
    print(len(d))
    score=d.mean(axis=0)
    maximum=np.max(abs(score/score[1:].std(axis=0)),axis=1)
    print("Overall",sum(maximum[1:]>=maximum[0]-1e-9))
    for i,s in enumerate(score.T):
        print(i,s[0],np.quantile(s[1:],[.025,.975]),sum(abs(s[1:])>=abs(s[0])-1e-9))
    with (grid.ROOT/"meaning/stack-ink.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("number line word reading x y holes area ink width".split())
        w.writerows(sorted(rows))


if __name__=="__main__":
    main()
