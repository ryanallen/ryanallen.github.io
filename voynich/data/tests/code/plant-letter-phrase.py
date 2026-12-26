"""Test for a misleading match in the prose herbal after removing repeated phrases."""
from collections import Counter,defaultdict
from itertools import combinations
import csv
import numpy as np
import grid
import formula


def scores(entries,take,mode,orders):
    n = len(entries)
    counts = Counter(w for ws in entries for w in ws)
    freq = Counter(c for w,v in counts.items() for c in set(w) for _ in range(v))
    letters = sorted(c for c,v in freq.items() if 2*n<=v<=38*n)
    lookup = {w:[int(c in w) for c in letters] for w in counts}
    triples = Counter(t for ws in entries for t in set(zip(ws,ws[1:],ws[2:])))
    bins = defaultdict(list)
    profiles,keep = [],[]
    for i,ws in enumerate(entries):
        marked = {j for k in range(38) if triples[tuple(ws[k:k+3])]>1 for j in range(k,k+3)}
        bg = [lookup[w] for j,w in enumerate(ws) if counts[w]>1
              and (take=="All" or (j<20)==(take=="Last"))
              and (mode=="Full" or (j in marked)==(mode=="Phrase"))]
        if not bg:
            continue
        for j,w in enumerate(ws):
            if counts[w]==1 and (take=="All" or (j>=20)==(take=="Last")):
                bins[len(w)].append((len(keep),w))
        profiles.append(np.mean(bg,axis=0))
        keep.append(i)
    pairs = [(i,j,u,v) for group in bins.values() for (i,u),(j,v) in combinations(group,2) if i!=j]
    if not pairs:
        return None
    left,right,u,v = zip(*pairs)
    a,b = np.array(left),np.array(right)
    x = np.array([lookup[w] for w in u])-np.array([lookup[w] for w in v])
    z = x@np.array(profiles).T
    ids = np.arange(len(pairs))
    pp = a*n+b
    weight = 1/np.bincount(pp)[pp]
    def value(order):
        return 50+50*np.sign((z[ids,order[a]]-z[ids,order[b]]).round(10))
    full = value(np.arange(len(keep)))
    other = [np.average(full,weights=weight*((a!=k)&(b!=k))) for k in range(len(keep)) if ((a!=k)&(b!=k)).any()]
    sims = np.array([np.average(value(order),weights=weight) for order in orders[:,keep].argsort(axis=1)])
    return len(keep),len(set(pp)),np.average(full,weights=weight),min(other),max(other),sims


def rows():
    book = [[w for line in e["lines"] for w in line] for e in formula.alchemical_entries()]
    book = [ws for ws in book if len(ws)>=40]
    assert len(book)==73
    for n in (60,73):
        orders = np.random.default_rng(813).random((999,n))
        for mode in ("Full","Outside","Phrase"):
            runs = []
            for part,sl in [("Start",slice(40)),("End",slice(-40,None))]:
                for take in ("All","Last","First"):
                    val = scores([ws[sl] for ws in book[:n]],take,mode,orders)
                    if val is not None:
                        runs.append([part,take,*val])
            high = np.max([abs(r[-1]-50) for r in runs],axis=0)
            for part,take,k,pairs,a,lo,hi,sims in runs:
                yield [n,mode,part,take,k,pairs,*[round(z,5) for z in (a,lo,hi,sims.mean())],
                       int((abs(sims-50)>=abs(a-50)-1e-9).sum()),int((high>=abs(a-50)-1e-9).sum())]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-phrase.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("entries mode part test eligible pairs right low high mixed one any".split())
        wr.writerows(data)
    for r in data:
        if r[2:4]==["End","First"] or r[-1]<50:
            print(*r)
