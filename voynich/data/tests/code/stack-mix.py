"""Count all six-sign repeats after shuffling the inner words of each line.

    python tools/stack-mix.py sources/corpora
"""
import csv
import grid
import importlib
import random
from collections import defaultdict
import numpy as np

span=importlib.import_module("stack-span")
readers=importlib.import_module("stack-readers")
N=500


def samples(named=False):
    data=[r for r in grid.read_voynich() if r["unit"]=="P" and not r["sequence"]]
    book=readers.load(data,{r["locus"] for r in data})
    for label,page,locs in span.original(named=True):
        pairs=[]
        for i,b in enumerate(page):
            if b is None:
                continue
            for j in range(max(0,i-5),i):
                a=page[j]
                if a is None or abs(a[0]-b[0])>3:
                    continue
                if any(y<z for w,f,x,y in a[1] if not f for v,g,u,z in b[1] if not g):
                    pairs.append((j,i))
        row=label,[book[l] for l in locs],pairs
        if named:
            yield (*row,locs[0].split(".")[0])
        else:
            yield row
    if named:
        return
    toy=random.Random(387)
    for name in ["Independent","Planted"]:
        for _ in range(25):
            page=[[tuple(toy.choices("abcdef",k=5)) for j in range(6)] for i in range(24)]
            if name=="Planted":
                for i in range(1,24,2):
                    page[i][1:3]=page[i-1][1:3]
            yield name,page,[(j,i) for i in range(24) for j in range(max(0,i-5),i)]


def shuffle(words,rng,codes,lengths=False):
    letters=[[codes.setdefault(g,len(codes)+1) for g in w] for w in words if w]
    assert letters and len(codes)<256
    # Store the first six signs of each word and the number used.
    length=np.array([min(len(w),6) for w in letters])
    words6=np.zeros((len(length),6),dtype=np.uint64)
    for i,w in enumerate(letters):
        words6[i,:length[i]]=w[:6]
    order=np.tile(np.arange(len(length)),(N+1,1))
    order[1:]=rng.permuted(order[1:],axis=1)
    lens=length[order]
    starts=lens.cumsum(axis=1)-lens
    seq=np.zeros((N+1,length.sum()+6),dtype=np.uint64)
    idx=np.arange(N+1)[:,None]
    for k in range(6):
        v=np.where(lens>k,words6[order,k],0)
        # For fixed k all starts differ within a row.
        seq[idx,starts+k]+=v
    six=np.zeros_like(starts,dtype=np.uint64)
    valid=starts+6<=length.sum()
    for k in range(6):
        ids=seq[idx,starts+k]
        six=256*six+ids
        if "?" in codes:
            valid&=ids!=codes["?"]
    return six,valid,lens if lengths else lens==6


def totals(rng,page,pairs):
    codes={}
    lines={i:shuffle(page[i],rng,codes) for i in sorted({k for p in pairs for k in p})}
    counts=np.zeros((2,2,4,N+1),dtype=np.int64)
    for j,i in pairs:
        a,u,x=lines[j]
        b,v,y=lines[i]
        same=a[:,:,None]==b[:,None,:]
        whole=x[:,:,None]&y[:,None,:]
        good=u[:,:,None]&v[:,None,:]
        for k,mask in enumerate((whole,~whole)):
            opp=good&mask
            n=opp.sum(axis=(1,2))
            h=(same&opp).sum(axis=(1,2))
            counts[int(i-j>1),k]+=[n,h,n>0,h>0]
    assert np.all(counts[:,0]==counts[:,0,:,:1])
    return counts


def main():
    rng=np.random.default_rng(387)
    check=[tuple("a"),tuple("bcdefgh"),tuple("a"),tuple("bcdefgh")]
    test=totals(rng,[check,check],[(0,1)])
    assert list(test[0,:,1,0])==[4,4]
    data=defaultdict(list)
    for name,page,pairs in samples():
        if pairs:
            data[name].append(totals(rng,page,pairs))
    rows=[]
    for name,values in data.items():
        merged=np.sum(values,axis=0)
        for k,kind in enumerate(["Inside","Across"]):
            a,b=merged[:,k]
            for label,i,j in [("Starts",0,1),("Pairs",2,3)]:
                if not np.all(a[i]) or not np.all(b[i]):
                    continue
                near,far=10000*a[j]/a[i],10000*b[j]/b[i]
                d=near-far
                v=[name,kind,label,a[j,0],a[i,0],b[j,0],b[i,0],near[0],far[0],d[0],
                   *[w[1:].mean() for w in [a[j],b[j],near,far,d]],*np.quantile(d[1:],[.025,.975]),N,
                   (d[1:]>=d[0]-1e-8).sum(),(d[1:]<=d[0]+1e-8).sum()]
                rows.append([round(float(r),5) if isinstance(r,float) else r for r in v])
                print(*rows[-1])
    with (grid.ROOT/"meaning/stack-mix.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book kind unit hits n more m near far diff one two a b d lo hi tries high low".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
