"""What if a reader split the maker's words at doubtful spaces?

    python tools/first-cuts.py sources/corpora SCRATCH
"""
from collections import Counter,defaultdict
import csv
import importlib
from pathlib import Path
from statistics import mean
import sys
import numpy as np
import grid

swap=importlib.import_module("first-swap")
nb=swap.nb


def rates():
    count=Counter()
    cuts=Counter()
    for r in grid.read_voynich():
        p=r["page"]
        if p not in nb.pages or r["unit"]!="P" or r["sequence"] or not nb.signs(r):
            continue
        for j,w in enumerate(r["body"].split(".")):
            if not w.replace(",","").isalpha():
                continue
            parts=[swap.spell(s) for s in w.split(",")]
            signs=swap.spell(w.replace(",",""))
            assert tuple(t for part in parts for t in part)==signs
            ends=set(np.cumsum(list(map(len,parts)))[:-1])
            for i,pair in enumerate(zip(signs,signs[1:]),1):
                for key in [(swap.hands[p],j==0),pair+(None,),pair+(p,)]:
                    count[key]+=1
                    cuts[key]+=int(i in ends)
    return count,cuts


def score(by,freq):
    _,use,seen,_=swap.prepare(by,freq)
    return [len(use),len(seen)]


def change(by,count,cuts,rng,details=None):
    where=defaultdict(list)
    for p,lines in by.items():
        for l,_,ws in lines:
            for j,w in enumerate(ws):
                if not w.isalpha():
                    continue
                s=swap.spell(w)
                for i,pair in enumerate(zip(s,s[1:]),1):
                    n=count[pair+(None,)]-count[pair+(p,)]
                    k=cuts[pair+(None,)]-cuts[pair+(p,)]
                    weight=(k+0.5)/(n+1)
                    where[swap.hands[p],j==0].append((l,j,i,weight))
    out=[]
    for weighted in (False,True):
        points=defaultdict(list)
        heads=rest=0
        for key,items in sorted(where.items()):
            n=round(len(items)*cuts[key]/count[key]) if count[key] else 0
            weights=np.array([r[-1] for r in items]) if weighted else None
            if weighted:
                weights/=weights.sum()
            for ix in rng.choice(len(items),n,replace=False,p=weights):
                l,j,i,_=items[ix]
                points[l,j].append(i)
                if j:
                    rest+=1
                else:
                    heads+=1
        pages=defaultdict(list)
        freq=Counter()
        for p,lines in by.items():
            for l,first,ws in lines:
                line=[]
                for j,w in enumerate(ws):
                    indices=points.get((l,j))
                    if not indices:
                        line.append(w)
                        continue
                    s=swap.spell(w)
                    limits=[0,*sorted(indices),len(s)]
                    line.extend("".join(s[a:b]) for a,b in zip(limits,limits[1:]))
                assert "".join(line)=="".join(ws)
                freq.update(line)
                pages[p].append((l,first,line))
        out.append(["By signs" if weighted else "Random",heads,rest,*score(pages,freq)])
        if details is not None:
            details.append((pages,freq))
    return out


def main():
    count,cuts=rates()
    rng=np.random.default_rng(281)
    rows=[]
    for tag,name,(by,freq) in swap.sources(Path(sys.argv[2])):
        if tag in ("IT","RF") or name=="Split":
            continue
        base=score(by,freq)
        for trial in range(48 if tag=="ZL" else 1):
            for method,a,b,n,k in change(by,count,cuts,rng):
                rows.append([tag,trial+1 if tag=="ZL" else name,method,a,b,*base,n,k,k-base[1]])
    assert len(rows)==192
    for real in [True,False]:
        for method in ["Random","By signs"]:
            sample=[r for r in rows if (r[0]=="ZL")==real and r[2]==method]
            print(real,method,[(min(c),round(mean(c),2),max(c)) for c in zip(*(r[3:] for r in sample))],
                  sum(r[9]<=-4 for r in sample),sum(r[8]>=4 for r in sample))
    with (grid.ROOT/"meaning/first-cuts.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("text run method first other before old after new change".split())
        wr.writerows(rows)


if __name__=="__main__":
    main()
