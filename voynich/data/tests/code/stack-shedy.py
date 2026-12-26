"""Remove common starts and compare repeated four-sign words in shuffled lines.

    python tools/stack-shedy.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
import random
from collections import defaultdict

mix=importlib.import_module("stack-mix")
rules=["All","Omit shedy","Omit sh then q","Omit either","Omit sh","Omit q"]


def samples():
    yield from mix.samples(named=True)
    rng=random.Random(394)
    for name in ("Separate","Together"):
        for k in range(20):
            page=[]
            for j in range(24):
                row=[tuple(rng.choices("abcdef",k=4)) for i in range(6)]
                a=rng.randrange(5)
                b=a+1 if name=="Together" else rng.choice([i for i in range(6) if i!=a])
                row[a]=("sh","e","d","y")
                row[b]=("q","o",*rng.choices("abcdef",k=2))
                page.append(row)
            yield name,page,[(j,i) for i in range(24) for j in range(max(0,i-5),i)],str(k+1)


def score(page,pairs,rng):
    codes={}
    lines={i:mix.shuffle(page[i],rng,codes,True) for i in sorted({k for p in pairs for k in p})}
    counts=np.zeros((2,len(rules),mix.N+1),dtype=int)
    key=sum(codes.get(c,255)*256**j for j,c in enumerate(("y","d","e","sh")))
    for j,i in pairs:
        a,u,x=lines[j]
        b,v,y=lines[i]
        same=(a[:,:,None]==b[:,None,:])&(u&(x==4))[:,:,None]&(v&(y==4))[:,None,:]
        t,r,s=np.nonzero(same)
        if not len(t):
            continue
        six=a[t,r]
        hit=(six>>16)==key
        starts=(six>>40)==codes.get("sh",0)
        nextq=((six>>8)&255)==codes.get("q",0)
        for k,exclude in enumerate([np.zeros(len(t),bool),hit,starts&nextq,hit|(starts&nextq),starts,nextq]):
            counts[int(i-j>1),k]+=np.bincount(t[~exclude],minlength=mix.N+1)
    return counts


def main():
    rng=np.random.default_rng(387)
    toy=[tuple("a"),tuple("bcdefgh"),tuple("a"),tuple("bcdefgh")]
    mix.totals(rng,[toy,toy],[(0,1)])
    data=defaultdict(dict)
    for name,page,pairs,p in samples():
        if pairs:
            assert p not in data[name]
            data[name][p]=score(page,pairs,rng)
    old={(r["book"],r["distance"]):r for r in grid.read_tsv(grid.ROOT/"meaning/stack-breaks.tsv")
         if r["first"]=="4"}
    rows=[]
    for name,pages in data.items():
        vals=np.array(list(pages.values()))
        for d,distance in enumerate(["Near","Far"]):
            for k,rule in enumerate(rules):
                page=vals[:,d,k,:]
                total=page.sum(axis=0)
                real=total[0]
                draws=total[1:]
                if not k and name.startswith("Voynich"):
                    before=old[name,distance]
                    assert real==int(before["hits"]) and np.isclose(draws.mean(),float(before["mixed"]))
                skip=total-page
                extra=skip[:,0]-skip[:,1:].mean(axis=1)
                worst=int(np.argmin(extra))
                high=(skip[:,1:]>=skip[:,:1]).sum(axis=1)
                r=[name,distance,rule,real,draws.mean(),*np.quantile(draws,[.025,.975]),
                   len(draws),sum(draws>=real),len(pages),int((page[:,0]>0).sum()),
                   list(pages)[worst] if extra.min()!=extra.max() else "-",
                   extra.min(),extra.max(),high.max()]
                rows.append([round(float(v),5) if isinstance(v,float) else v for v in r])
                print(*rows[-1])
    with (grid.ROOT/"meaning/stack-shedy.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book distance rule hits mixed low high tries more pages seen omitted least most max".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
