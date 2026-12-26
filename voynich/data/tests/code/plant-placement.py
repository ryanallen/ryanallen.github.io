"""Count adjacent pairs over all placements of a word within lines or pages."""
from collections import Counter,defaultdict
import csv
from functools import lru_cache
import importlib
import itertools
from math import comb

import grid
import numpy as np

shifts = importlib.import_module("plant-shifts")


@lru_cache(None)
def ways(sizes,k):
    if k<2:
        return (comb(sum(sizes),k),)
    states = Counter({(0,0,False):1})
    for n in sizes:
        for i in range(n):
            nxt = Counter()
            for (used,pairs,last),count in states.items():
                nxt[used,pairs,False] += count
                if used<k:
                    nxt[used+1,pairs+int(i>0 and last),True] += count
            states = nxt
    result = tuple(states[k,j,False]+states[k,j,True] for j in range(k))
    assert sum(result)==comb(sum(sizes),k)
    return result


def check():
    for sizes in ((4,),(2,3),(3,1,5),(1,2,1,3)):
        ends = set(np.cumsum(sizes))
        for k in range(sum(sizes)+1):
            counts = Counter()
            for p in itertools.combinations(range(sum(sizes)),k):
                counts[sum(i+1 in p and i+1 not in ends for i in p)] += 1
            assert tuple(counts[j] for j in range(max(1,k)))==ways(sizes,k)
    assert ways((3,),2)==(1,2)


def count(lines,u):
    observed = 0
    dist = np.array([1.])
    for parts in lines:
        k = 0
        for a in parts:
            k += a.count(u)
            observed += sum(x==y==u for x,y in zip(a,a[1:]))
        if k>=2:
            ways_here = np.asarray(ways(tuple(map(len,parts)),k),dtype=float)
            dist = np.convolve(dist,ways_here/ways_here.sum())
    assert abs(dist.sum()-1)<1e-10 and dist[observed]>0
    low = dist[:observed+1].sum()
    high = dist[observed:].sum()
    both = min(1.,2*min(low,high))
    return [observed,round(float(dist@np.arange(len(dist))),6),
            *[round(float(x),8) for x in (low,high,both,min(1.,20*both))]]


def rows():
    for name,space,parts,w in shifts.sources():
        pages = defaultdict(list)
        for _,slots in parts:
            pages[slots[0][0].split(".")[0]].append([w[k] for k in slots])
        stretches = [a for page in pages.values() for a in page]
        freq = Counter(u for a in stretches for u in a)
        for word in sorted(freq,key=lambda k:(-freq[k],k))[:10]:
            for label,lines in [("Line",[[a] for a in stretches]),("Page",list(pages.values()))]:
                yield [name,space,word,freq[word],label,*count(lines,word)]


if __name__=="__main__":
    check()
    data = list(rows())
    assert [r[5:7] for r in data[:2]]==[[4,8.038961],[4,11.644439]]
    with (grid.ROOT/"meaning/plant-placement.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces word count group observed expected low high both adjusted".split())
        wr.writerows(data)
    for i in range(0,120,20):
        a = data[i:i+20]
        print(a[0][:2],a[0][5:],a[1][5:],min(a,key=lambda r:r[-2])[2:])
