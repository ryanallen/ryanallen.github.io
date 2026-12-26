"""Assign one-use words with a separate stretch of repeated words as evidence."""
from collections import Counter,defaultdict
from itertools import combinations
from statistics import mean
import csv
import importlib
import numpy as np
import grid

prior = importlib.import_module("plant-letter-once")


def measure(entries,test):
    counts = Counter(w for ws in entries for w in ws)
    freq = Counter(c for ws in entries for w in ws for c in set(w) if c.isalpha())
    letters = sorted(c for c,v in freq.items() if 120<=v<=2280)
    lookup = {w:[int(c in w) for c in letters] for w in counts}
    groups,profiles = defaultdict(list),[]
    for i,ws in enumerate(entries):
        bg = ws if test=="All" else ws[:20] if test=="Last" else ws[20:]
        fg = ws if test=="All" else ws[20:] if test=="Last" else ws[:20]
        other = [lookup[w] for w in bg if counts[w]>1]
        if not other:
            continue
        for w in fg:
            if counts[w]==1:
                groups[len(w)].append((len(profiles),w))
        profiles.append(np.mean(other,axis=0))
    n = len(profiles)
    assert n>1
    left,right,words = [],[],[]
    for pairs in groups.values():
        for (i,u),(j,v) in combinations(pairs,2):
            if i!=j:
                left.append(i)
                right.append(j)
                words.append((u,v))
    left,right = np.array(left),np.array(right)
    pair = left*n+right
    cells,tallies = np.unique(pair,return_counts=True)
    weights = 1/(len(cells)*np.bincount(pair)[pair])
    assert abs(weights.sum()-1)<1e-9
    x = np.array([lookup[u] for u,v in words])-np.array([lookup[v] for u,v in words])
    z = x@np.array(profiles).T
    ids = np.arange(len(pair))
    def score(order):
        diff = z[ids,order[left]]-z[ids,order[right]]
        return 50+50*np.sum(np.sign(np.round(diff,10))*weights)
    actual = score(np.arange(n))
    rng = np.random.default_rng(811)
    mixed = np.array([score(rng.permutation(n)) for _ in range(99)])
    random = [50+50*np.sum((2*rng.integers(2,size=len(pair))-1)*weights) for _ in range(99)]
    return [len(letters),n,len(cells),len(pair),*[round(t,5) for t in (actual,mixed.mean(),mean(random))],
            int((mixed>=actual-1e-9).sum())]


def rows():
    for src,seed,book in prior.books():
        for label,sl in [("Start",slice(40)),("End",slice(-40,None))]:
            entries = [ws[sl] for ws in book]
            assert len(entries)==60 and all(len(ws)==40 for ws in entries)
            for test in ("All","Last","First"):
                yield [src,seed,label,test,*measure(entries,test)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-latin.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial part test letters entries pairs words right mixed random matches".split())
        wr.writerows(data)
    for r in data:
        if not r[1]:
            sims = [t[8] for t in data if t[1] and t[2:4]==r[2:4]]
            print(*r,round(mean(sims),3),sum(s>=r[8] for s in sims))
