"""Check which last words lose their boxes and whether the space changes.

    python tools/room-lost-words.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import mmap
import numpy as np
import re

src=importlib.import_module("room-washington")
readers=importlib.import_module("labels-readers")
N=2000


def raw(pages):
    assert set(pages)<=readers.t.DEV
    pattern=rb"(?m)^(?:"+b"|".join(re.escape(p.encode()) for p in sorted(pages))+rb")\t[^\r\n]*"
    boxes={}
    with (grid.ROOT/"glyphs/boxes.tsv").open("rb") as f:
        with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
            for m in re.finditer(pattern,data):
                p,l,j,*rest=m[0].decode().split("\t")
                assert (l,int(j)) not in boxes and p in pages
                boxes[l,int(j)]=rest
    return boxes


def reason(word,box):
    if not box:
        return "No row"
    w,t,x,y,u,v,match,fit=box
    if w!=word:
        assert re.sub(r"@(\d+);",r"@\1",w.replace(",",""))==word
        return "Space mark" if w.replace(",","")==word else "Rare mark"
    if "?" in w:
        return "Unclear"
    if w!=t:
        if "+" in t:
            return "Several boxes"
        return "Different"
    if match!="1.00":
        return "Partial"
    if not fit[:1].isdigit() or int(x)>=int(u) or int(y)>=int(v):
        return "Fit"
    return "Kept"


def sample():
    pages={p for p,v in src.dots.pages().items() if v[1]}
    assert len(pages)==31
    boxes=raw(pages)
    copies=[]
    for lines in (grid.read_voynich(),readers.read("IT2a-n.txt",pages),readers.read("RF1b-e.txt",pages)):
        bodies={}
        for r in lines:
            if r["page"] in pages and r["unit"]=="P" and not r["sequence"]:
                assert r["locus"] not in bodies
                bodies[r["locus"]]=r
        copies.append(bodies)
    for l,r in copies[0].items():
        versions=[grid.words_of(d[l]["body"],split) if l in d else []
                  for split in (False,True) for d in copies]
        first=versions[0]
        if len(first)>=5:
            box=boxes.get((l,len(first)))
            why=reason(first[-1],box)
            yield r["page"],r["end"],why,versions,box

def compare(data,j,rng):
    results=defaultdict(list)
    for p,end,why,versions,box in data:
        first=versions[0]
        row=versions[j]
        if len(row)<3:
            continue
        size=[len(grid.eva_signs(w)) for w in row]
        old=first[-1]
        last=row[-1]
        gap=last!=old and (old=="".join(row[-2:]) or last=="".join(first[-2:]))
        same=old==last
        exact=bool(box and box[1].replace("+","")==old)
        nums=(size[-1]-np.mean(size[1:-1]),int(same),int(gap),int(exact),
              int("?" in old),int(len(row)!=len(first)))
        for key in ([why,"Missing"] if why!="Kept" else [why]):
            results[key].append(((p,end),nums))
    pool=defaultdict(list)
    for k,nums in results["Kept"]+results["Missing"]:
        pool[k].append(nums[0])
    for name,items in sorted(results.items()):
        counts=defaultdict(int)
        for k,nums in items:
            counts[k]+=1
        n=len(items)
        widths=np.zeros(N)
        for k,count in counts.items():
            values=np.array(pool[k])
            idx=np.argsort(rng.random((N,len(values))),axis=1)[:,:count]
            widths+=values[idx].sum(axis=1)
        widths/=n
        values=np.array([v for k,v in items])
        extra=values[:,0].mean()
        row=[("ZL","IT","RF")[j%3],"Closed" if j<3 else "Open",name,n,extra,
             *list(values[:,1:].sum(axis=0).astype(int)),*np.quantile(widths,[.025,.5,.975]),
             N,sum(widths>=extra-1e-9),sum(widths<=extra+1e-9)]
        yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def main():
    data=list(sample())
    assert len(data)==1228 and sum(v[2]!="Kept" for v in data)==283
    rng=np.random.default_rng(462)
    rows=[]
    for j in range(6):
        for row in compare(data,j,rng):
            rows.append(row)
            if not j or row[2]=="Missing" or row[2]=="Space mark":
                print(*row)
    with (grid.ROOT/"meaning/room-lost-words.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy gaps reason n extra same split boxes doubt count low mid high tries above below".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
