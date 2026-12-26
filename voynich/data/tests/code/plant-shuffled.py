"""Shuffle the clear lines within pages, optionally preserving word outlines."""
from collections import Counter, defaultdict
import csv
import importlib
import random

import grid
import numpy as np

clear = importlib.import_module("plant-clear-lines")
signs = clear.units.signs


def layout(t,w):
    chosen = []
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        i = 0
        while i+1<len(ls):
            a,b = ls[i:i+2]
            if not (a[2] or b[1] or a[3] or b[3]) and min(a[0],b[0])>=2:
                chosen.extend((p[0],row[-1]) for row in (a,b))
                i += 2
            else:
                i += 1
    assert len(set(chosen))==len(chosen)==568
    lines = set(chosen)
    return sorted(k for k in w if k[:2] in lines)


def measure(t,w):
    keys = layout(t,w)
    selected = set(keys)
    _,_,edges = clear.direction.layouts(t,w)
    inside = [(x,y) for _,x,y in edges if x in selected and y in selected]
    compare = clear.test(set(w))
    def score(rule,seed,words):
        where = defaultdict(set)
        for s,x,y in edges:
            where[words[x],words[y]].add(s)
        row, = [r for r in compare(["Book",seed],None,where,words) if r[2:4]==["Joined",2]]
        return [rule,seed,len(keys),sum(words[k]!=w[k] for k in keys),len(inside),
                sum(words[x]==w[x] and words[y]==w[y] for x,y in inside),*row[4:]]
    return keys,score


def rows():
    t,w,_ = clear.direction.ends.visitor.context()
    keys,score = measure(t,w)
    ref = score("Book",0,w)
    assert ref[-1]==3.003003
    yield ref
    for rule in ("Page","Ends","Length"):
        bins = defaultdict(list)
        for k in keys:
            a = signs(w[k])
            group = [k[0]]
            if rule!="Page":
                group.extend([a[0],a[-1]])
            if rule=="Length":
                group.append(len(a))
            bins[tuple(group)].append(k)
        for seed in range(647001,647200):
            rng = random.Random(seed)
            words = w.copy()
            for slots in bins.values():
                bag = [w[k] for k in slots]
                rng.shuffle(bag)
                words.update(zip(slots,bag,strict=True))
            assert Counter((k[0],words[k]) for k in keys)==Counter((k[0],w[k]) for k in keys)
            yield score(rule,seed,words)


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-shuffled.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed words changed pairs kept blocks sheets choices unequal wins losses gain".split())
        wr.writerows(data)
    print(data[0])
    for name in ("Page","Ends","Length"):
        a = np.array([row[2:] for row in data if row[0]==name])
        print(name,a.mean(0).round(5),np.quantile(a[:,-1],[.05,.5,.95,1]),sum(a[:,-1]>=data[0][-1]))
