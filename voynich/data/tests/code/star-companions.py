"""Ask which companions occur on lines where a chosen spelling doubles."""
from bisect import bisect_right
from collections import Counter
import csv
from fractions import Fraction
import importlib
from itertools import accumulate,product
from math import prod
import random

import grid
import numpy as np

base = importlib.import_module("star-double-counts")
line = base.line


def page(parts,w,top,rule):
    counts,obs,companions = [],[],[]
    for l,i,row in parts:
        if row.count(w)<2:
            continue
        have,_,ways = base.distribution(row,(w,),rule)
        dist = Counter()
        for (k,_),v in ways.items():
            dist[k] += v
        counts.append(dist)
        obs.append(have[0])
        companions.append([u in row for u in top])
    def event(state):
        return tuple(sum(k for k,c in zip(state,companions) if c[j]) for j in range(len(top)))
    outcomes = Counter()
    for state in product(*counts):
        if sum(state)==sum(obs):
            outcomes[event(state)] += prod(c[k] for c,k in zip(counts,state))
    assert event(obs) in outcomes
    return sum(obs),event(obs),outcomes


def measure(pages,sheets,w,top,rule,n=4999):
    rng = random.Random(735000)
    draws = np.zeros((n,len(top)),dtype=int)
    exact = [[] for u in top]
    total = 0
    for p in sorted(sheets):
        no,obs,dist = page(pages[p],w,top,rule)
        total += no
        weights = list(accumulate(dist.values()))
        sampled = [bisect_right(weights,rng.randrange(weights[-1])) for _ in range(n)]
        draws += np.array(list(dist))[sampled]
        for j in range(len(top)):
            counts = Counter()
            for state,k in dist.items():
                counts[state[j]] += k
            exact[j].append((obs[j],counts))
    chances = []
    report = []
    for j,parts in enumerate(exact):
        obs,d = line.lone.combine(parts)
        ways = sum(d.values())
        mean = sum(k*v for k,v in d.items())/ways
        tails = [Fraction(sum(v for k,v in d.items() if k>=i),ways) for i in range(total+1)]
        report.append([w,top[j],total,obs,round(mean,7),round(float(tails[obs])*100,7)])
        chances.append(tails)
    best = min(chances[j][r[3]] for j,r in enumerate(report))
    rank = {u:j for j,u in enumerate(sorted(set(t for ts in chances for t in ts)))}
    results = np.array([[rank[x] for x in ts] for ts in chances])[np.arange(len(top)),draws].min(axis=1)
    for j,r in enumerate(report):
        threshold = chances[j][r[3]]
        yield [*r,int(threshold==best),int(np.sum(results<=rank[threshold]))]


def rows():
    sheets,_ = line.marked.groups.prev.omit.fake.aside.setup()
    for name,space,kind,pages,_ in line.readings(sheets):
        freq = Counter(w for p in sheets for _,_,a in pages[p] for w in a)
        for w in line.lone.pair:
            top = sorted((u for u in freq if u!=w),key=lambda u:(-freq[u],u))[:20]
            assert set(line.lone.pair)-{w}<=set(top)
            for rule in ("Free","Before"):
                for r in measure(pages,sheets,w,top,rule):
                    yield [name,space,"Numbered" if kind=="Three" else kind,rule,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-companions.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces kind rule word companion doubles actual mean chance best hits".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[1]=="Closed" and (r[5] in line.lone.pair or r[-2]):
            print(*r)
