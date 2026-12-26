"""After a four-sign word and qo, do the rest of the signs repeat?

    python tools/stack-rest.py sources/corpora
"""
import csv
import grid
import importlib
import random
import numpy as np
from collections import Counter,defaultdict
from itertools import product

shedy=importlib.import_module("stack-shedy")
N=2000


def books():
    yield from shedy.samples()
    rng=random.Random(402)
    for mode in ("Independent","Copies"):
        for p in range(20):
            page=[]
            for i in range(24):
                w=tuple("qo"+"".join(rng.choices("abcdef",k=3)))
                if mode=="Copies" and i%2:
                    w=page[i-1][1]
                page.append([("sh","e","d","y"),w])
            yield mode,page,[(j,i) for i in range(24) for j in range(max(0,i-5),i)],str(p)


def sample():
    positions=defaultdict(list)
    pairs=defaultdict(list)
    for name,page,links,p in books():
        pool=positions[name]
        ids=defaultdict(list)
        for i in sorted({k for pair in links for k in pair}):
            words=[w for w in page[i] if w]
            for u,v in zip(words,words[1:]):
                if len(u)==4 and v[:2]==("q","o") and "?" not in u+v:
                    ids[i].append(len(pool))
                    pool.append((p,u,v))
        for a,b in links:
            for i,j in product(ids[a],ids[b]):
                if pool[i][1]==pool[j][1]:
                    pairs[name].append((i,j,int(b-a>1)))
    return positions,pairs


def score(name,pool,pairs,rule,rng):
    groups=defaultdict(list)
    for i,(p,u,v) in enumerate(pool):
        groups[u,p if rule=="Page" else "-"].append(i)
    mix=np.tile(np.arange(len(pool)),(N+1,1))
    for ids in groups.values():
        if len(ids)>1:
            mix[1:,ids]=rng.permuted(mix[1:,ids],axis=1)
    for k in (3,4,0):
        codes={}
        w=np.array([codes.setdefault(v[:k or None],len(codes)+1) if len(v)>=k else 0 for p,u,v in pool])
        possible={}
        for ids in groups.values():
            counts=Counter(w[ids])
            yes=any(g and n>=2 for g,n in counts.items())
            no=len(counts)>1 or 0 in counts
            for i in ids:
                possible[i]=yes and no
        for d,label in enumerate(["Near","Far"]):
            total=np.zeros(N+1,dtype=int)
            tries=np.zeros(N+1,dtype=int)
            fixed=0
            for i,j,where in pairs:
                if d!=where:
                    continue
                a,b=w[mix[:,i]],w[mix[:,j]]
                same=(a==b)&(a!=0)
                total+=same
                tries+=(a!=0)&(b!=0)
                if not possible[i]:
                    assert same.min()==same.max()
                    fixed+=1
                assert possible[i]==possible[j]
            values=total[1:]
            if len(pairs):
                yield [name,rule,label,k or "Full",len(pool),sum(t[-1]==d for t in pairs),tries[0],total[0],
                       tries[1:].mean(),values.mean(),*np.quantile(values,[.025,.975]),N,
                       sum(values>=total[0]),sum(values<=total[0]),fixed,sum(values==total[0])]


def main():
    rng=np.random.default_rng(402)
    positions,pairs=sample()
    rows=[]
    for name,pool in positions.items():
        print(name,len(pool),len(pairs[name]))
        for rule in ("Book","Page"):
            for r in score(name,pool,pairs[name],rule,rng):
                rows.append([round(float(x),5) if isinstance(x,float) else x for x in r])
                if name=="Voynich B" or (r[3]=="Full" and rule=="Page"):
                    print(*rows[-1])
    with (grid.ROOT/"meaning/stack-rest.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book pool distance signs starts pairs n hits tries avg low high shuffles above below fixed tied".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
