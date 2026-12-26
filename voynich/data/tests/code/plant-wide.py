"""Does any spelling visit unusually many different plant chapters?"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from math import comb

import grid
import numpy as np

four = importlib.import_module("plant-four")
other = four.other


def score(chapters):
    chosen = [c[:40] for c in chapters if len(c)>=40]
    n = len(chosen)//4*4
    vocab = sorted(set(w for c in chosen[:n] for w in c))
    code = {w:i for i,w in enumerate(vocab)}
    ids = np.array([[code[w] for w in c] for c in chosen[:n]],dtype=np.int32)
    counts = np.bincount(ids.ravel())
    expected = np.array([n*(1-comb(40*n-int(v),40)/comb(40*n,40)) for v in counts])

    def occupied(x):
        where = x.ravel()*n+np.repeat(np.arange(n),40)
        return (np.bincount(where,minlength=n*len(vocab)).reshape(-1,n)>0).sum(1)

    actual = occupied(ids)
    win = np.argmax(actual-expected)
    gap = actual[win]-expected[win]
    # Only a word that could reach this gap even with no repeats can tie or win.
    keep = np.flatnonzero(np.minimum(n,counts)-expected >= gap-1e-10)
    def reaches(x):
        return any(np.count_nonzero((x==i).any(1))-expected[i] >= gap-1e-10 for i in keep)
    rng = np.random.default_rng(573)
    tallies = []
    for axis in (None,0):
        high = 0
        for i in range(999):
            mock = rng.permuted(ids,axis=axis)
            hit = reaches(mock)
            if i<3:
                assert hit == ((occupied(mock)-expected).max()>=gap-1e-10)
            high += hit
        tallies.append(high)
    return [n,vocab[win],counts[win],actual[win],expected[win],gap,*tallies]


def rows():
    (_,latin),(_,german) = list(four.endings.herbals())
    for label,book in [("Latin",latin),("German",german),("Body",list(map(four.strip_head,german)))]:
        yield [label,"-",*score(book)]
    mock = [["alpha","beta"]+[str(38*i+j) for j in range(38)] for i in range(76)]
    yield ["Fixed","-",*score(mock)]
    t,w,s = other.long.layout()
    t,w,_ = other.warm.subset(t,"Plants",w,s)

    def gather(words,rule,seed):
        by = defaultdict(list)
        for (p,l,i),word in words.items():
            by[p].append(word)
        return [rule,seed,*score([by[p[0]] for p in t["pages"][2:]])]

    yield gather(w,"Voynich","-")

    def trial(pair):
        seed,rule = pair
        out = other.warm.generate(t,seed,rule,w,four.both.node)
        return gather(out,rule,seed)

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(567000+i,rule) for i in range(12) for rule in four.both.rules])


if __name__ == "__main__":
    data = list(rows())
    assert data[3][3:6]==["alpha",76,76] and data[3][-1]==999
    with (grid.ROOT/"meaning/plant-wide.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed n lead copies chapter expected gap all place".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for r in data[:5]:
        print(*r)
    for rule in four.both.rules:
        a = np.array([r[7:] for r in data if r[0]==rule])
        print(rule, a.min(0),a.max(0))
