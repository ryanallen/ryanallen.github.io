"""Compare the sign count at the same line ends under six space readings.

    python tools/room-six-copies.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import re

src=importlib.import_module("room-washington")
readers=importlib.import_module("labels-readers")
N=5000


def matched():
    valid={p:x for p,x in src.dots.pages().items() if x[1]}
    assert len(valid)==31 and set(valid)<=readers.t.DEV
    pos=src.dots.boxes.boxes(valid)
    data=defaultdict(list)
    text=list(grid.read_voynich())
    for r in text:
        p=r["page"]
        if p not in valid or r["unit"]!="P" or r["sequence"]:
            continue
        words=grid.words_of(r["body"],False)
        if len(words)<5:
            continue
        row=[pos[p].get((r["locus"],j)) for j in range(1,len(words)+1)]
        if all(b and b[0]==w for w,b in zip(words,row)) and all(a[1]<b[1] for a,b in zip(row,row[1:])):
            data[p].append((r["locus"],row[-1][2]/valid[p][3]))
    copies=[]
    for it in (text,readers.read("IT2a-n.txt",set(valid)),readers.read("RF1b-e.txt",set(valid))):
        bodies={}
        for r in it:
            if r["page"] in valid and r["unit"]=="P" and not r["sequence"]:
                assert r["locus"] not in bodies
                bodies[r["locus"]]=r["body"]
        copies.append(bodies)
    used=0
    for p,lines in data.items():
        limit=np.percentile([x for l,x in lines],90)-.05
        for l,x in lines:
            if x>=limit:
                used+=1
                yield p,l,[grid.words_of(d.get(l,""),sep) for sep in (False,True) for d in copies]
    assert used==280


def flags(versions):
    if min(map(len,versions))<5:
        return ["Available"]
    flags=["Available","Common"]
    last=len({v[-1] for v in versions})==1 and versions[0][-1].isalpha()
    count=len(set(map(len,versions)))==1
    if last:
        flags.append("Last")
    if count:
        flags.append("Count")
    if last and count:
        flags.append("Both")
    if len({tuple(v[-3:]) for v in versions})==1 and "".join(versions[0][-3:]).isalpha():
        flags.append("Last three")
    return flags


def main():
    source=list(matched())
    rng=np.random.default_rng(460)
    rows=[]
    for j,label in enumerate(["ZL","IT","RF"]*2):
        changed=sum(v[j%3]!=v[j%3+3] for p,l,v in source)
        for mode in ("Typed","Joined"):
            data=defaultdict(list)
            for p,l,versions in source:
                words=versions[j]
                if len(words)<5:
                    continue
                sizes=[]
                for w in words[1:]:
                    if mode=="Joined":
                        w=re.sub("ch|sh","C",w)
                    sizes.append(len(grid.eva_signs(w)))
                a=np.array(sizes)
                dif=(len(a)*a-a.sum())/(len(a)-1)
                samples=np.r_[dif[-1],rng.choice(dif,N)]
                for key in flags(versions):
                    data[key].append((p,samples))
            for key,items in data.items():
                v=np.mean([x for p,x in items],axis=0)
                row=[label,"Open" if j>=3 else "Closed",changed,mode,key,len({p for p,x in items}),
                     len(items),v[0],*np.quantile(v[1:],[.025,.5,.975]),N,sum(v[1:]<=v[0]+1e-9)]
                rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
                if key in ("Available","Both","Last three") and (mode=="Typed" or not j):
                    print(*rows[-1])
    with (grid.ROOT/"meaning/room-six-copies.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy spaces changed count group pages lines extra low mid high tries below".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
