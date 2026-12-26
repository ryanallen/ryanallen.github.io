"""Compare the writing at a stem with ordinary words on that same line."""
from collections import defaultdict,Counter
import csv
import grid
import importlib
import numpy as np

stems=importlib.import_module("stem-words")
N=5000


def sizes():
    sheets,widths,lines,plain,clean=stems.layout()
    refs=defaultdict(list)
    for (l,j),(w,n,y) in clean.items():
        for key in [w,n]:
            refs[key].append((sheets[lines[l][0]],y))
    scores={}
    for (l,j),(w,n,y) in clean.items():
        for mode,key in [("Spelling",w),("Length",n)]:
            donors=[v for s,v in refs[key] if s!=sheets[lines[l][0]]]
            if donors:
                scores[l,j,mode]=100*(y/np.mean(donors)-1)
    return sheets,lines,plain,scores


def rows():
    sheets,lines,plain,scores=sizes()
    marked=defaultdict(set)
    sample=[]
    for (p,l,k,x,y,gap,n),m in zip(stems.cards(),stems.marks):
        marked[l].update([k,k+1])
        if m=="s":
            sample.append((p,l,k,n))
    assert len(sample)==88
    rng=np.random.default_rng(528)
    for mode in ["Spelling","Length"]:
        def inner(l,k):
            return [i for i in range(2,lines[l][1]) if i not in marked[l] and i not in (k,k+1)
                    and (l,i,mode) in scores]
        def compare(l,k,j):
            if (l,j,mode) not in scores:
                return None
            others=inner(l,k)
            if not others:
                return None
            return scores[l,j,mode]-np.mean([scores[l,i,mode] for i in others])
        for group in ("53r","Others"):
            for place in ("Before","After"):
                d=int(place=="After")
                for source in ("Clear","Same"):
                    kept=defaultdict(list)
                    skip=Counter()
                    for p,l,k,n in sample:
                        if (p=="f53r")!=(group=="53r"):
                            continue
                        j=k+d
                        if (l,j,mode) not in scores:
                            skip["word"]+=1
                            continue
                        real=compare(l,k,j)
                        if real is None:
                            skip["inside"]+=1
                            continue
                        if source=="Clear":
                            options=[compare(t,k,j) for t in plain[n] if sheets[lines[t][0]]!=sheets[p]]
                            options=[v for v in options if v is not None]
                        else:
                            inside=inner(l,k)
                            # A pretend break needs two neighboring interior words.
                            choices=[i for i in inside if i+1 in inside]
                            avg=np.mean([scores[l,i,mode] for i in inside])
                            options=[scores[l,i+d,mode]-avg for i in choices]
                        if not options:
                            skip["control"]+=1
                            continue
                        kept[p].append(np.r_[real,rng.choice(options,N)])
                    n=sum(map(len,kept.values()))
                    assert n+sum(skip.values())==(4 if group=="53r" else 84)
                    base=[group,place,mode,source,n,skip["word"],skip["inside"],skip["control"],len(kept)]
                    if not n:
                        yield base+["-"]*6
                        continue
                    means=np.array([np.mean(v,axis=0) for v in kept.values()])
                    positive=sum(means[:,0]>means[:,1:].mean(axis=1))
                    observed,*draws=means.mean(axis=0)
                    draws=np.array(draws)
                    yield base+[positive,observed,draws.mean(),*np.quantile(draws,[.025,.975]),
                                sum(draws>=observed-1e-9)]


if __name__=="__main__":
    with (grid.ROOT/"meaning/stem-line.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("group side mode control used word inside omitted pages wider real avg low high above".split())
        for r in rows():
            row=[round(float(v),4) if isinstance(v,float) else v for v in r]
            wr.writerow(row)
            print(*row)
