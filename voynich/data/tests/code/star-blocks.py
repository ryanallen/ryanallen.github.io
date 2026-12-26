"""Move lines in pairs or rotate paragraphs around the two selected places.

    python tools/star-blocks.py sources/corpora
"""
import csv
import grid
import importlib
import math
import numpy as np

src=importlib.import_module("star-rank")
N=5000


def move(p,how,lock,rng):
    size=len(p)
    order=np.tile(np.arange(size),(N+1,1))
    n=max(0,size-2*lock)
    possible=1
    if how=="Shift" and n:
        shift=rng.integers(n,size=(N,1))
        order[1:,lock:lock+n]=(np.arange(n)+shift)%n+lock
        possible=n
    if how=="Pairs" and n>=2:
        k=n//2
        left=2*rng.permuted(np.tile(np.arange(k),(N,1)),axis=1)+lock
        order[1:,lock:lock+2*k:2]=left
        order[1:,lock+1:lock+2*k:2]=left+1
        possible=math.factorial(k)
    lengths=np.array(list(map(len,p)))
    starts=lengths.cumsum()-lengths
    shifts=starts[order]-(np.cumsum(lengths[order],axis=1)-lengths[order])
    offsets=np.repeat(shifts.ravel(),lengths[order].ravel()).reshape(N+1,-1)
    words=np.array([w for line in p for w in line],dtype=np.int16)
    idx=offsets+np.arange(len(words))
    assert (idx[0]==np.arange(len(words))).all()
    return words[idx],possible


def compare(book,how,lock,rng):
    selected=[]
    best=np.full(N+1,N+1,dtype=int)
    total=0
    for leaf,(turn,paras) in book.items():
        matrices=[move(p,how,lock,rng) for p in paras]
        if leaf=="f108":
            end=matrices
        if leaf=="f111":
            center=end+matrices
        for complete,parts in [(False,matrices)]+([(True,center)] if leaf=="f111" else []):
            lens=np.array([p.shape[1] for p,num in parts])
            ends=np.cumsum(lens)
            text=np.concatenate([p for p,num in parts],axis=1)
            sums=np.pad(text.cumsum(axis=1,dtype=np.int16),((0,0),(1,0),(0,0)))
            for j,q in enumerate(ends[:-1],1):
                if complete and j!=len(end):
                    continue
                if q<50 or q+50>ends[-1]:
                    continue
                total+=1
                dif=2*sums[:,q]-sums[:,q-50]-sums[:,q+50]
                scores=abs(dif).sum(axis=1)
                ranks=np.bincount(scores)[::-1].cumsum()[::-1][scores]
                best=np.minimum(best,ranks)
                if complete or (leaf,j) in (("f108",20),("f111",6)):
                    possible=math.prod(num for i,(p,num) in enumerate(parts)
                                       if ends[i]>q-50 and ends[i]-lens[i]<q+50)
                    name="Opening" if complete else leaf
                    selected.append([name,how,"Fixed" if lock else "Free",*dif[0],scores[0]/150,
                                     possible,len(set(scores)),N,ranks[0]-1])
    assert total==131
    for row in selected:
        yield row+[sum(best<=row[-1]+1)-1]


def main():
    rng=np.random.default_rng(488)
    key,book=next(src.copies())
    assert key=="ZL"
    with (grid.ROOT/"meaning/star-blocks.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("place move edges dy ed al difference possible distinct tries here anywhere".split())
        for how in ("Shift","Pairs"):
            for lock in (0,1):
                for row in compare(book,how,lock,rng):
                    values=[round(float(v),6) if isinstance(v,float) else v for v in row]
                    w.writerow(values)
                    print(*values)


if __name__=="__main__":
    main()
