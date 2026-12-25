"""How many disjoint patches of four close neighbors occur on a page?

    python tools/labels-patches.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
import re
from rapidfuzz.distance.Levenshtein import distance

readers=importlib.import_module("labels-readers")
baths=importlib.import_module("labels-baths")
N=5000


def sample():
    pages=set(baths.paragraphs())
    lines=[r for r in grid.read_voynich() if r["page"] in pages]
    allowed={r["locus"] for r in lines if r["unit"]=="P"}
    assert len(pages)==16 and pages<=readers.t.DEV
    for name,path in [("ZL",None),("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        source=readers.read(path,pages) if path else lines
        copy={r["locus"]:r for r in source if r["unit"]=="P"}
        assert set(copy)==allowed
        samples={p:[] for p in sorted(pages)}
        prev=None
        for base in lines:
            if base["unit"]!="P":
                prev=None
                continue
            r=copy[base["locus"]]
            p=r["page"]
            line=int(r["locus"].split(".")[1])
            if not r["body"] or r["sequence"]:
                prev=None
                continue
            if base["start"] or prev!=(p,line):
                samples[p].append([])
            prev=None if base["end"] else (p,line+1)
            for j,w in enumerate(grid.words_of(r["body"],False),1):
                if not re.fullmatch(r"(?:[a-z]|@\d{3})+",w):
                    samples[p].append([])
                    continue
                samples[p][-1].append((line,j,tuple(grid.eva_signs(w))))
        if name=="ZL":
            assert samples==baths.paragraphs()
        yield name,samples


def count(block,rng):
    n=len(block)
    lines=np.array([line for line,j,w in block])
    order=np.tile(np.arange(n),(N+1,1))
    for k in np.unique(lines):
        ix=np.flatnonzero(lines==k)
        order[1:,ix]=rng.permuted(order[1:,ix],axis=1)
    costs=np.full((n,n),2,dtype=np.int8)
    for j,(k,_,w) in enumerate(block):
        for m in np.flatnonzero((lines==k)|(lines==k+1)):
            costs[j,m]=distance(w,block[m][2],score_cutoff=1)
    diff=costs[order[:,:-1],order[:,1:]]
    for rule,ok in enumerate([diff<=1,diff==1]):
        running=np.pad(ok.cumsum(axis=1),((0,0),(1,0)))
        hits=(running[:,8:]-running[:,:-8])>=4
        totals=np.zeros(N+1,dtype=int)
        starts=[]
        for i in np.flatnonzero(hits.any(axis=0)):
            take=np.flatnonzero(hits[:,i])
            if not len(take):
                continue
            if take[0]==0:
                starts.append(f"{block[i][0]}.{block[i][1]}")
            totals[take]+=1
            hits[take,i:i+9]=False
        assert totals[0]==len(starts)
        yield rule,totals,starts


def main():
    rows=[]
    for name,pages in sample():
        rng=np.random.default_rng(349)
        totals=np.zeros((2,len(pages),N+1),dtype=int)
        locations=[[[] for _ in pages] for rule in range(2)]
        for j,blocks in enumerate(pages.values()):
            for block in blocks:
                if len(block)<9:
                    continue
                for rule,v,starts in count(block,rng):
                    totals[rule,j]+=v
                    locations[rule][j].extend(starts)
        rank=np.empty_like(totals)
        for r,j in np.ndindex(totals.shape[:2]):
            col=totals[r,j]
            rank[r,j]=np.bincount(col)[::-1].cumsum()[::-1][col]
        best=rank.min(axis=1)
        both=best.min(axis=0)
        for rule,mode in enumerate(["Include","Exclude"]):
            maximum=totals[rule].max(axis=0)
            for j,p in enumerate(pages):
                col=totals[rule,j]
                k=rank[rule,j,0]
                rows.append([name,mode,p,col[0]," ".join(locations[rule][j]) or "-",N,
                             round(float(col[1:].mean()),5),k-1,int((maximum[1:]>=col[0]).sum()),
                             int((best[rule,1:]<=k).sum()),int((both[1:]<=k).sum())])
                if col[0] or p=="f84v":
                    print(*rows[-1])
    with (grid.ROOT/"meaning/labels-patches.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy repeats page count starts tries mean high maximum unusual either".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
