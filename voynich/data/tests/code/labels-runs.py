"""Find equally long runs of similar labels in transcription order.

    python tools/labels-runs.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import grid
import numpy as np
from rapidfuzz.distance.Levenshtein import distance

near=importlib.import_module("labels-near")
N=20000
names={**near.NAMES,"Z":"Zodiac","C":"Section C","T":"Rosettes"}


def blocks():
    selected=set().union(*near.sample()[0].values())
    assert len(selected)==20
    pages=defaultdict(dict)
    for r in grid.read_voynich():
        if r["unit"]!="L" or r["sequence"]:
            continue
        p=r["page"]
        num=int(r["locus"].split(".")[1])
        words=grid.words_of(r["body"],False)
        if words and all(w.isalpha() for w in words):
            d=pages[p,r["section"]]
            assert num not in d
            d[num]=words
    for (p,s),d in sorted(pages.items()):
        for i in sorted(d):
            if i-1 in d:
                continue
            entries=[]
            while i+len(entries) in d:
                entries.append(d[i+len(entries)])
            if len(entries)>=7:
                groups=["f75v"] if p=="f75v" else (["Other 19"] if p in selected else [])+["All other pages",names[s]]
                yield p,i,entries,groups


def scores(entries,rng,fixed):
    n=len(entries)
    close=lambda a,b:int(distance(a,b)<=1)
    within=np.array([sum(close(a,b) for a,b in zip(e,e[1:])) for e in entries])
    bridge=np.array([[close(e[-1],f[0]) for f in entries] for e in entries])
    widths=np.array(list(map(len,entries)))
    order=np.tile(np.arange(n),(N+1,1))
    for w in sorted(set(widths)) if fixed else [None]:
        ix=np.flatnonzero(widths==w) if fixed else np.arange(n)
        order[1:,ix]=rng.permuted(order[1:,ix],axis=1)
    def rolling(a,k):
        return np.lib.stride_tricks.sliding_window_view(a,k,axis=1).sum(axis=2)
    totals=rolling(widths[order],7)
    values=rolling(within[order],7)+rolling(bridge[order[:,:-1],order[:,1:]],6)
    for j in range(n-6):
        words=sum(entries[j:j+7],[])
        assert totals[0,j]==len(words)
        assert values[0,j]==sum(close(a,b) for a,b in zip(words,words[1:]))
    return totals,values


def trial(fixed):
    rng=np.random.default_rng(332+int(fixed))
    hist=defaultdict(lambda:np.full(N+1,-1))
    observed=defaultdict(list)
    for p,i,entries,groups in blocks():
        totals,values=scores(entries,rng,fixed)
        for w in np.unique(totals):
            top=np.where(totals==w,values,-1).max(axis=1)
            for g in groups:
                key=(g,int(w))
                np.maximum(hist[key],top,out=hist[key])
                for j in np.flatnonzero(totals[0]==w):
                    observed[key].append((int(values[0,j]),p,i+int(j)))
    rows=[]
    for (g,w),h in sorted(hist.items()):
        rows0=observed[g,w]
        if not rows0 and w!=9:
            continue
        best=int(h[0])
        assert best==max((v[0] for v in rows0),default=-1)
        winners=" ".join(f"{p}.{i}" for v,p,i in rows0 if v==best) or "-"
        possible=int((h[1:]>=0).sum())
        count=int((h[1:]>=best).sum()) if rows0 else "-"
        four=int((h[1:]>=4).sum())
        rows.append(["Same sizes" if fixed else "Free",g,w,len(rows0),sum(v>=4 for v,p,i in rows0),
                     best if rows0 else "-",winners,N,possible,count,four])
    return rows


def main():
    rows=trial(False)+trial(True)
    for r in rows:
        if r[2]==9 or r[4]>0 or r[1]=="All other pages":
            print(*r)
    with (grid.ROOT/"meaning/labels-runs.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule group words windows four best starts tries possible high match".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
