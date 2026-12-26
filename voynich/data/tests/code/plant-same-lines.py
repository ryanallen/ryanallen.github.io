"""Count repeated triples afresh on the same positions in three typed readings."""
from collections import Counter,defaultdict
import csv
import importlib
import random

import grid
import numpy as np

reading = importlib.import_module("plant-readings")
direction = importlib.import_module("plant-direction")


def layout():
    t,w,_ = direction.ends.visitor.context()
    _,_,edges = direction.layouts(t,w)
    sizes = {l:n for ls in t["lines"][2:] for n,_,_,_,l in ls}
    copies = list(reading.copies(set(sizes)))
    good = {l for l,n in sizes.items() if all(len(d.get(l,[]))==n for _,_,d in copies)}
    keep = {k for k in w if k[1] in good and all(d[k[1]][k[2]].isalpha() for _,_,d in copies)}
    assert all(copies[0][2][l][i]==w[p,l,i] for p,l,i in keep)
    right = {x:y for _,x,y in edges if x in keep and y in keep}
    left = set(right.values())
    parts = []
    for s,x,y in edges:
        if x in left or x not in right:
            continue
        a = [x]
        while a[-1] in right:
            a.append(right[a[-1]])
        if len(a)>=3:
            parts.append((s,a))
    print(len(sizes),len(good),len({a[0][1] for _,a in parts}),sum(len(a)-2 for _,a in parts))
    return parts,copies


def leader(counter):
    if not counter:
        return "-",0
    n = max(counter.values())
    return "/".join(sorted(k for k,v in counter.items() if v==n)),n


def triples(parts,words):
    where = defaultdict(set)
    for s,line in parts:
        a = [words[k] for k in line]
        for u in zip(a,a[1:],a[2:]):
            where[u].add(s)
    return sorted(t for t,v in where.items() if len(v)>1)


def rows():
    parts,copies = layout()
    for key,space,d in copies:
        fixed = {k:d[k[1]][k[2]] for _,line in parts for k in line}
        for seed in [0,*range(666001,666100)]:
            words = fixed.copy()
            if seed:
                rng = random.Random(seed)
                for s,line in parts:
                    bag = [words[k] for k in line]
                    rng.shuffle(bag)
                    words.update(zip(line,bag,strict=True))
            allruns = triples(parts,words)
            runs = [t for t in allruns if len(set(t))==3]
            word,n = leader(Counter(w for t in runs for w in t))
            pair,m = leader(Counter(" ".join(u) for t in runs for u in (t[:2],t[1:])))
            yield [key,space,seed,sum(len(a)-2 for _,a in parts),len(allruns),len(runs),word,n,pair,m,
                   " / ".join(" ".join(t) for t in runs) or "-"]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-same-lines.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed places runs different word n pair m examples".split())
        wr.writerows(data)
    for i in range(0,len(data),100):
        a = np.array([[r[j] for j in (5,7,9)] for r in data[i+1:i+100]])
        print(data[i],a.mean(0).round(4),np.sum(a>=[data[i][j] for j in (5,7,9)],axis=0))
