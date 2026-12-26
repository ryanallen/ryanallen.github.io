"""Does moving each word to the height of its neighbors change the widths?

    python tools/room-level.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

strips=importlib.import_module("room-strips")
N=2000


def sample():
    valid=strips.dots.pages()
    pos=strips.dots.boxes.boxes(valid)
    lines={r["locus"]:grid.words_of(r["body"],False) for r in grid.read_voynich()
           if r["page"] in valid and r["unit"]=="P" and not r["sequence"]}
    ends={r["locus"] for r in grid.read_voynich() if r["end"] and r["page"] in valid and r["unit"]=="P"}
    pictured={("f78r.3",3),("f78r.34",3),("f75r.10",7),("f75r.37",2),("f75r.11",5),("f75r.37",2),("f39r.7",7),("f39r.16",4),("f75r.14",7),("f75r.40",3)}
    for p,(s,old,file,width,height) in valid.items():
        pool=defaultdict(list)
        for (l,j),(w,a,b,y) in pos[p].items():
            if l in lines and 1<j<len(lines[l]) and lines[l][j-1]==w:
                pool[w].append((a,b,y,l,j))
        mid=np.mean(np.percentile([i[2] for g in pool.values() for i in g],[10,90]))
        kept=defaultdict(list)
        with Image.open(file) as im:
            assert im.size==(width,height)
            arr=np.asarray(im.convert("L"))
            for w,v in sorted(pool.items()):
                if len({r[2]>=mid for r in v})<2:
                    continue
                for a,b,y,l,j in v:
                    base=strips.measure(arr,a,b,y,43,5)
                    if not base:
                        continue
                    u,v=pos[p].get((l,j-1)),pos[p].get((l,j+1))
                    if not u or not v or not u[1]+u[2]<a+b<v[1]+v[2]:
                        if (l,j) in pictured:
                            print(l,j,"no neighbors")
                        continue
                    t=(a+b-u[1]-u[2])/(v[1]+v[2]-u[1]-u[2])
                    center=u[3]+t*(v[3]-u[3])
                    other=strips.measure(arr,a,b,center,43,5)
                    if (l,j) in pictured:
                        print(l,j,round(center-y,1),round(float(base[0]),1),round(float(other[0]),1) if other else "-")
                    if other:
                        kept[w].append((l,j,y>=mid,b-a,base[0],other[0],l in ends))
        yield p,s,old,kept



def wins(g,rng):
    pairs=[(i,j) for i,r in enumerate(g) for j,s in enumerate(g) if r[2] and not s[2] and r[0]!=s[0]]
    if not pairs:
        return
    i,j=np.array(pairs).T
    vals=np.array([v[3:6] for v in g])
    idx=np.tile(np.arange(len(g)),(N+1,1))
    idx[1:]=rng.permuted(idx[1:],axis=1)
    d=vals[idx[:,i]]-vals[idx[:,j]]
    return ((d>0)+.5*(d==0)).mean(axis=1)


def main():
    rng=np.random.default_rng(429)
    data=defaultdict(lambda:defaultdict(list))
    counts=defaultdict(int)
    for p,s,old,words in sample():
        for remove in (False,True):
            keep=[]
            for g in words.values():
                score=wins([v for v in g if not (remove and v[-1])],rng)
                if score is not None:
                    keep.append(score)
            if keep:
                key=("First" if old else "Others","No last lines" if remove else "All")
                data[key][s].append(np.mean(keep,axis=0))
                counts[key]+=len(keep)
    rows=[]
    for key,group in sorted(data.items()):
        box,first,second=np.mean([np.mean(v,axis=0) for v in group.values()],axis=0).T
        for name,v in zip(("Box","Ink","Neighbors","Change"),[box,first,second,second-first]):
            row=[*key,name,len(group),sum(map(len,group.values())),counts[key],
                 v[0],*np.quantile(v[1:],[.025,.5,.975]),N,sum(v[1:]>=v[0]-1e-9),sum(v[1:]<=v[0]+1e-9)]
            rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/room-level.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group lines measure sheets pages types score low mid high tries above below".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
