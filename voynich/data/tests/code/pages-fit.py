"""Keep the span of a line when moving it between pages.

    python tools/pages-fit.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import json
from math import comb
import numpy as np

src=importlib.import_module("pages-faces")
lost=importlib.import_module("room-lost-words")
N=500


def load(keys):
    raw=lost.raw(keys)
    manifest=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))
    widths={}
    for p in sorted(keys):
        path,=(grid.ROOT/"sources/yale/pages").glob("*-"+p+".jpg")
        entry=manifest["items"][int(path.name[:3])-1]
        assert entry["label"]["none"]==[p[1:]],p
        widths[p]=entry["width"]
    lines=defaultdict(list)
    for r in grid.read_voynich():
        p=r["page"]
        if p not in keys or r["unit"]!="P" or r["sequence"]:
            continue
        ws=grid.words_of(r["body"],False)
        words=[w for w in ws if w.isalpha()]
        if not words:
            continue
        coords=[raw.get((r["locus"],j+1)) for j in range(len(ws))]
        bucket=-1
        if all(c and c[7][:1].isdigit() and 0<=int(c[2])<int(c[4])<=widths[p] for c in coords):
            if all(int(a[4])<=int(b[2]) for a,b in zip(coords,coords[1:])):
                bucket=int(10*(int(coords[-1][4])-int(coords[0][2]))/widths[p])
        lines[p].append((bucket,words))
    return lines


def sample(rng,group,lines,rule,size):
    data=[(i,b,w) for i,p in enumerate(group) for b,w in lines[p]]
    owner=np.array([i for i,b,w in data])
    widths=np.array([b for i,b,w in data])
    lens=np.array([len(w) for i,b,w in data])
    starts=np.where(np.diff(owner,prepend=-1)!=0)[0]
    need=N
    batches=[]
    failed=0
    while need:
        ix=np.tile(np.arange(len(data)),(need,1))
        if rule=="Free":
            ix=rng.permuted(ix,axis=1)
        if rule in ("Bins","Fixed"):
            for val in np.unique(widths):
                if val<0 and rule=="Fixed":
                    continue
                ix[:,widths==val]=rng.permuted(ix[:,widths==val],axis=1)
        valid=(np.add.reduceat(lens[ix],starts,axis=1)>=size).all(axis=1)
        batches.append(ix[valid])
        need-=valid.sum()
        failed+=(~valid).sum()
        assert failed<1000000
    order=np.vstack(batches)
    moved=np.empty_like(order)
    moved[np.arange(N)[:,None],order]=owner
    slots=np.repeat(moved,lens,axis=1)
    ids={}
    kinds=np.array([ids.setdefault(w,len(ids)) for i,b,words in data for w in words])
    result={}
    for j,p in enumerate(group):
        r,q=np.where(slots==j)
        cnt=np.bincount(r*len(ids)+kinds[q],minlength=N*len(ids)).reshape(N,-1)
        total=cnt.sum(axis=1)
        prob=np.zeros_like(cnt,dtype=float)
        for k in np.unique(total):
            which=total==k
            probs=np.array([1-comb(int(k)-c,size)/comb(int(k),size) for c in range(cnt[which].max()+1)])
            prob[which]=probs[cnt[which]]
        result[p]=prob
    return result,failed,len(owner),sum(widths<0),np.sum(moved==owner)/N

def rows():
    meta,words=src.src.sample()
    groups=defaultdict(list)
    for key,g,p,ws in src.sample():
        groups[meta[p[0]][:-1]].append(p)
    lines=load({p for p in meta if meta[p][:-1] in groups})
    rng=np.random.default_rng(489)
    for size in (35,10):
        for rule in ("Book","Free","Bins","Fixed"):
            totals=np.zeros(4)
            pairs=[]
            for key,sets in sorted(groups.items()):
                pages=sorted(p for p in lines if meta[p][:-1]==key)
                probs,*counts=sample(rng,pages,lines,rule,size)
                totals+=counts
                for a,b,c,d in sets:
                    pairs.append(((probs[b]*probs[c]).sum(axis=1),(probs[a]*probs[d]).sum(axis=1)))
            i,o=np.mean(pairs,axis=0)
            lead=i-o
            level=(i+o)/2
            if rule=="Book":
                target=lead[0],level[0]
            if size==10:
                assert totals[0]==0
            yield [size,rule,*totals[:3].astype(int),totals[3]/totals[1],
                   level.mean(),lead.mean(),*np.quantile(lead,[.025,.975]),
                   N,sum(lead>=target[0]-1e-9),sum(level<=target[1]+1e-9)]


def main():
    with (grid.ROOT/"meaning/pages-fit.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("words rule repeats lines missing stayed level lead low high tries above below".split())
        for r in rows():
            values=[round(float(v),6) if isinstance(v,float) else v for v in r]
            print(*values)
            w.writerow(values)


if __name__=="__main__":
    main()
