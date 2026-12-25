"""Look for nine-word runs of close neighbors in ordinary bath paragraphs.

    python tools/labels-baths.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import numpy as np
import random
import re
from rapidfuzz.distance.Levenshtein import distance

N=2000


def paragraphs():
    pages=defaultdict(list)
    prev=None
    for r in grid.read_voynich():
        p=r["page"]
        if r["section"]!="B" or r["hand"]!="2" or r["unit"]!="P" or r["sequence"]:
            prev=None
            continue
        idx=int(r["locus"].split(".")[1])
        if r["start"] or prev!=(p,idx):
            pages[p].append([])
        prev=(p,idx+1)
        for j,w in enumerate(grid.words_of(r["body"],False),1):
            if not re.fullmatch(r"(?:[a-z]|@\d{3})+",w):
                pages[p].append([])
                continue
            pages[p][-1].append((idx,j,tuple(grid.eva_signs(w))))
        if r["end"] or not r["body"]:
            prev=None
    return pages


def controls():
    rng=random.Random(348)
    for rule in ["Independent","Repeated","Changed"]:
        rows=[]
        for i in range(100):
            entry=[]
            for j in range(9):
                w=tuple(rng.choices("abcdef",k=5))
                if j and rule!="Independent":
                    w=entry[-1][2]
                    if rule=="Changed":
                        k=rng.randrange(5)
                        w=w[:k]+(rng.choice("abcdef".replace(w[k],"")),)+w[k+1:]
                entry.append((i+1,j+1,w))
            rows.append(entry)
        yield rule,rows


def trial(data,rng):
    for block in data:
        if len(block)<9:
            continue
        n=len(block)
        order=np.tile(np.arange(n),(N+1,1))
        line=[r[0] for r in block]
        spans={}
        for i,k in enumerate(line):
            spans.setdefault(k,[]).append(i)
        for ix in spans.values():
            order[1:,ix]=rng.permuted(order[1:,ix],axis=1)
        diff=np.full((n,n),2,dtype=np.int8)
        for j,(k,_,a) in enumerate(block):
            for v in (k,k+1):
                for m in spans.get(v,()):
                    diff[j,m]=distance(a,block[m][2],score_cutoff=1)
        adj=diff[order[:,:-1],order[:,1:]]
        for exact in [True,False]:
            good=adj<=1 if exact else adj==1
            scores=np.lib.stride_tricks.sliding_window_view(good,8,axis=1).sum(axis=2)
            for stride in [1,9]:
                vals=scores[:,::stride]
                locs=" ".join(f"{a}.{b}" for a,b,w in (block[int(i)*stride] for i in np.flatnonzero(vals[0]>=4)))
                yield (exact,stride),vals.shape[1],(vals>=4).sum(axis=1),vals.max(axis=1),locs


def main():
    rng=np.random.default_rng(348)
    counts=defaultdict(list)
    for p,data in [*sorted(paragraphs().items()),*controls()]:
        for rule,n,yes,high,where in trial(data,rng):
            counts[rule,p].append((n,yes,high,where))
            if p.startswith("f") and p!="f75v":
                counts[rule,"Other bath pages"].append((n,yes,high,""))
    rows=[]
    for ((exact,step),p),results in sorted(counts.items()):
        n,yes,high,where=zip(*results)
        total=sum(yes)
        best=np.maximum.reduce(high)
        if p=="Repeated":
            assert np.all(total==(100 if exact else 0))
        if p=="Changed":
            assert total[0]==100
        rows.append([p,"Include" if exact else "Exclude",step,sum(n),total[0],best[0],N,
                     round(float(total[1:].mean()),5),int((total[1:]>=total[0]).sum()),
                     int((best[1:]>=4).sum()),int((best[1:]>=best[0]).sum()),
                     (" ".join(v for v in where if v) or "-") if p.startswith("f") else "-"])
        if not p.startswith("f") or p=="f75v" or (step==1 and total[0]):
            print(*rows[-1])
    with (grid.ROOT/"meaning/labels-baths.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page repeats step windows four best mixes mean match any high starts".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
