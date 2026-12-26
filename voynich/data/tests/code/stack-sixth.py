"""After keeping q in place, how often does the sixth sign also agree?

    python tools/stack-sixth.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from collections import Counter,defaultdict
from itertools import combinations,product
import random

shedy=importlib.import_module("stack-shedy")
N=2000


def fake(prob):
    rng=random.Random(400)
    for label in ("Free sixth","Page sixth","Independent","Even free","Even page"):
        for p in range(40):
            page=[]
            fixed="o" if rng.random()<prob else "a"
            for j in range(24):
                words=[tuple(rng.choices("abcdef",k=4)) for _ in range(6)]
                a=rng.randrange(5)
                if label!="Independent":
                    words[a]=("sh","e","d","y")
                    sixth=fixed if label=="Page sixth" else ("o" if rng.random()<prob else "a")
                    if label=="Even free":
                        sixth=rng.choice("oa")
                    if label=="Even page":
                        sixth="oa"[p%2]
                    words[a+1]=("q",sixth,*rng.choices("abcdef",k=2))
                else:
                    words[a]=tuple(rng.choices("ab",k=4))
                    words[a+1]=("q",rng.choice("oa"),*rng.choices("abcdef",k=2))
                page.append(words)
            yield label,page,[(j,i) for i in range(24) for j in range(max(0,i-5),i)],str(p)


def collect(books):
    positions=defaultdict(list)
    pairs=defaultdict(list)
    for name,page,links,p in books:
        ids=defaultdict(list)
        pool=positions[name]
        for i in sorted({k for pair in links for k in pair}):
            words=[w for w in page[i] if w]
            for j,w in enumerate(words):
                if len(w)!=4 or "?" in w:
                    continue
                tail=sum(words[j+1:j+3],())[:2]
                if len(tail)==2 and "?" not in tail:
                    ids[i].append(len(pool))
                    pool.append((p,w,tail[0]=="q",tail[1]))
        for a,b in links:
            for i,j in product(ids[a],ids[b]):
                if pool[i][1:3]==pool[j][1:3] and pool[i][2]:
                    pairs[name].append((i,j,int(b-a>1)))
    return positions,pairs


def cross(values):
    def count(src):
        return sum(n*(n-1)//2 for n in Counter(src).values())
    return count((w,g) for p,w,g in values)-count(values),count(w for p,w,g in values)-count((p,w) for p,w,g in values)


def score(name,pool,pairs,rng):
    use=[(p,w,g) for p,w,q,g in pool if q]
    hits,tries=cross(use)
    groups=defaultdict(list)
    codes={}
    v=np.zeros(len(pool),dtype=int)
    for i,(p,w,q,g) in enumerate(pool):
        v[i]=codes.setdefault(g,len(codes))
        groups[w,q].append(i)
    joined=np.tile(v,(N+1,1))
    for ids in groups.values():
        if len(ids)>1:
            joined[1:,ids]=rng.permuted(joined[1:,ids],axis=1)
    for distance,label in enumerate(["Near","Far"]):
        links=[(i,j) for i,j,k in pairs if k==distance]
        counts=np.zeros(N+1,dtype=int)
        for i,j in links:
            counts+=joined[:,i]==joined[:,j]
        if name=="Voynich B":
            assert counts[0]==[15,42][distance]
        yield [name,label,len(use),sum(g=="o" for p,w,g in use),len(set(g for p,w,g in use)),
               len(links),counts[0],counts[1:].mean(),*np.quantile(counts[1:],[.025,.975]),
               N,sum(counts[1:]>=counts[0]),sum(counts[1:]<=counts[0]),tries,hits]


def main():
    positions,pairs=collect(shedy.samples())
    sixth=[g for p,w,q,g in positions["Voynich B"] if q]
    prob=sixth.count("o")/len(sixth)
    pos,pr=collect(fake(prob))
    positions.update(pos)
    pairs.update(pr)
    rng=np.random.default_rng(400)
    rows=[]
    for name,pool in positions.items():
        for row in score(name,pool,pairs[name],rng):
            rows.append([round(float(a),5) if isinstance(a,float) else a for a in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/stack-sixth.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book distance places o types chances same avg low high trials more less cross hits".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
