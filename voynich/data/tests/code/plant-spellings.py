"""Compare the spellings of tiny words at equal sample sizes inside lines."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

tiny = importlib.import_module("plant-tiny")
warm = tiny.warm


def summary(a,b,c,seed):
    vocab = sorted(set(a+b+c))
    index = {w:i for i,w in enumerate(vocab)}
    groups = [np.array([index[w] for w in g]) for g in (a,b,c)]
    count = np.array([np.bincount(g,minlength=len(vocab)) for g in groups])
    share = count/count.sum(axis=1,keepdims=True)
    n = min(map(len,groups))
    half = len(a)//2
    rng = np.random.default_rng(seed)

    def distance(x,y):
        return abs(x-y).sum(axis=-1)*.5

    def frequencies(g):
        return np.bincount(g,minlength=len(vocab))/len(g)

    samples,split = [],[]
    for _ in range(99):
        full = rng.permutation(groups[0])
        split.append(distance(frequencies(full[:half]),frequencies(full[half:2*half])))
        scores = [frequencies(full[:n])]+[frequencies(rng.permutation(g)[:n]) for g in groups[1:]]
        samples.append(distance(scores[0],np.array(scores[1:])))
    return [len(a),len(b),len(c),n,*distance(share[0],share[1:]),*np.mean(samples,0),half,np.mean(split)]


def rows():
    t,w,s = warm.long.layout()
    t,w,s = warm.subset(t,"Plants",w,s)
    ix = tiny.size.places(t,w,s)[0]["Middle"]
    keys = list(w)
    mid = [keys[i] for i in ix]

    def collect(words):
        groups = {1:[],2:[]}
        for k in mid:
            v = words[k]
            n = warm.long.unused.shape(v)[1]
            if n in groups:
                groups[n].append(v)
        return groups

    book = collect(w)
    assert [len(book[i]) for i in (1,2)]==[120,399]
    adjusted = tiny.change(t,tiny.rules["Tiny"])

    def one(seed):
        groups = [book]+[collect(warm.generate(x,seed,"",w,tiny.size.node)) for x in (t,adjusted)]
        return seed,groups

    counts = {1:[Counter() for _ in range(3)],2:[Counter() for _ in range(3)]}
    with ThreadPoolExecutor(3) as pool:
        for seed,groups in pool.map(one,range(586000,586016)):
            for n in (1,2):
                lists = [g[n] for g in groups]
                for counter,g in zip(counts[n],lists,strict=True):
                    counter.update(g)
                yield [n,seed,*summary(*lists,seed*10+n)]
    for n,cs in counts.items():
        names = set().union(*cs)
        delta = sorted(names,key=lambda w:(-abs(cs[2][w]-cs[0][w]),w))
        print(n,"book, same, tiny",[(w,*(c[w]/16 for c in cs)) for w in delta[:10]])


if __name__ == "__main__":
    assert summary(["a","a"],["a","a"],["b","b"],0)[4:8]==[0,1,0,1]
    data = list(rows())
    with (grid.ROOT/"meaning/plant-spellings.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("size seed book base tiny draw raw weighted before after half split".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
    for n in (1,2):
        x = np.array([r[2:] for r in data if r[0]==n])
        print(n,x.mean(0).round(5),int((x[:,5]<x[:,4]).sum()),int((x[:,7]<x[:,6]).sum()))
