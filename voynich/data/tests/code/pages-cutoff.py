"""Check which width groups keep pages above fifty words.

    python tools/pages-cutoff.py sources/corpora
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
                bucket=int(20*(int(coords[-1][4])-int(coords[0][2]))/widths[p])
        lines[p].append((bucket,words))
    return lines



def rows():
    meta,words=src.src.sample()
    keys=sorted({meta[p[0]][:-1] for _,_,p,_ in src.sample()})
    lines=load({p for p in meta if meta[p][:-1] in keys})
    rng=np.random.default_rng(492)
    for bins,fix in [(0,False),(10,False),(10,True),(20,False),(20,True)]:
        whole=np.ones(N,bool)
        total=0
        stayed=exact=0
        for key in keys:
            ps=sorted(p for p in lines if meta[p][:-1]==key)
            data=[(j,b,len(w)) for j,p in enumerate(ps) for b,w in lines[p]]
            owner,width,length=np.array(data).T
            tag=width//(20//bins) if bins else width*0
            order=np.tile(np.arange(len(tag)),(N,1))
            for b in np.unique(tag):
                if b!=-1 or not fix:
                    order[:,tag==b]=rng.permuted(order[:,tag==b],axis=1)
            sums=np.add.reduceat(length[order],np.where(np.diff(owner,prepend=-1)!=0)[0],axis=1)
            passed=(sums>=50).all(axis=1)
            whole&=passed
            page=(owner[order]==owner)
            slot=(order==np.arange(len(tag)))
            total+=page.size
            stayed+=page.sum()
            exact+=slot.sum()
            yield [bins,"Still" if fix else "Trade"," ".join(key),N,passed.sum(),page.mean(),slot.mean(),
                   *[sum(sums[:,ps.index(p)]<50) if p in ps else "-"
                     for p in ("f10v","f11r","f52r","f53r")]]
        yield [bins,"Still" if fix else "Trade","All",N,sum(whole),stayed/total,exact/total]+["-"]*4


def main():
    with (grid.ROOT/"meaning/pages-cutoff.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("bins missing group tries kept stayed exact ten eleven fiftytwo fiftythree".split())
        count=0
        for r in rows():
            out=[round(float(v),6) if isinstance(v,float) else v for v in r]
            w.writerow(out)
            count+=1
            if r[2] in ("All","1 A H B","1 A H G"):
                print(*out)
        print(count)


if __name__=="__main__":
    main()
