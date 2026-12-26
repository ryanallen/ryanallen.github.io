"""Look for a word that occupies every other position in a stretch of writing."""
from collections import defaultdict
import csv
import importlib
import sys

import grid
import numpy as np
import texts_all

once = importlib.import_module("first-once")
pair = importlib.import_module("pair-order")
rng = np.random.default_rng(552)
width = 24


def scan(words, trials=0, floor=1):
    # Missing words and page ends break a stretch. A line ending does not.
    v = np.array([w or "" for w in words])
    ok = v!=""
    sel = np.flatnonzero(ok)
    if len(v)<width:
        return 0,0,np.zeros(trials+1,dtype=int)
    good = np.lib.stride_tricks.sliding_window_view(ok,width).all(axis=1)
    peaks = np.zeros(trials+1,dtype=int)
    if not good.any():
        return 0,0,peaks
    _,x,num = np.unique(v[sel],return_inverse=True,return_counts=True)
    sample = np.full((trials+1,len(v)),-1,dtype=int)
    sample[0,sel] = x
    if trials:
        sample[1:,sel] = rng.permuted(np.tile(x,(trials,1)),axis=1)
    signs = np.where(np.arange(len(v))%2,1,-1)
    for j in np.argsort(-num):
        if num[j]<max(floor,peaks.min()):
            break
        sums = np.zeros((trials+1,len(v)+1),dtype=np.int32)
        np.cumsum((sample==j)*signs,axis=1,out=sums[:,1:])
        scores = np.abs(sums[:,width:]-sums[:,:-width])
        peaks = np.maximum(peaks,scores[:,good].max(axis=1))
    return 1,int(good.sum()),peaks


def stats(pages,trials=0,floor=1):
    m,n=0,0
    hits = np.zeros(trials+1,dtype=int)
    high = hits.copy()
    for words in pages:
        active,count,peak = scan(words,trials,floor)
        m+=active
        n+=count
        high = np.maximum(high,peak)
        hits += peak>=6
    return m,n,high,hits


def rows():
    books = dict(once.books())
    positions = {name:dict(once.positions(b)) for name,b in books.items()}
    keep = set.intersection(*(set(x) for x in positions.values()))
    template = defaultdict(list)
    for (p,l),(_,ws) in books["Book"].items():
        template[p].extend((p,l,i) for i in range(len(ws)))
    for name,pos in positions.items():
        pages = [[pos[k] if k in keep else None for k in keys] for keys in template.values()]
        m,n,a,h = stats(pages)
        if name=="Book":
            _,_,b,c = stats(pages,1000,min(6,a[0]))
            assert b[0]==a[0] and c[0]==h[0]
            yield [name,"Working",m,n,a[0],h[0],int(sum(b[1:]>=a[0])),int(sum(c[1:]>=h[0]))]
        else:
            yield [name,"Invented",m,n,a[0],h[0],"-","-"]
    _,w,_ = plant_layout()
    originals = texts_all.bible(sys.argv[1])
    with (grid.ROOT/"meaning/pair-list.tsv").open(encoding="utf8") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            if r["kind"]!="Translation" or float(r["excess"])>=0:
                continue
            name = r["name"]
            v = [x for p in originals["Bible, "+name] for line in p for x in line][6001:12002]
            first = int(r["first"])-1
            stop = first+int(r["size"])
            pieces = defaultdict(list)
            for k,word in zip(list(w)[first:stop],v[first:stop],strict=True):
                pieces[k[0]].append(word)
            for group,parts in (("Together",[v[first:stop]]),("Page breaks",list(pieces.values()))):
                m,n,a,h = stats(parts)
                yield [name,group,m,n,a[0],h[0],"-","-"]
    other = ["nu"+c for c in "abcdefghijkl"]
    mixed = [x for name in other for x in ("ta",name)]
    for name,seq in (("Alternating",mixed),("Blocks",["ta"]*12+other)):
        m,n,a,h = stats([seq])
        yield [name,"Invented list",m,n,a[0],h[0],"-","-"]


def plant_layout():
    t,w,s = pair.long.layout()
    return pair.warm.subset(t,"Plants",w,s)


if __name__=="__main__":
    assert scan(["a","b"]*12)[2][0]==12 and scan(["a"]*24)[2][0]==0
    assert scan(["a","b"]*11+[None,"b"])[1]==0
    data = list(rows())
    with (grid.ROOT/"meaning/pair-alternate.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("name kind pages places peak hits high many".split())
        wr.writerows(data)
    for r in data:
        print(*r)
