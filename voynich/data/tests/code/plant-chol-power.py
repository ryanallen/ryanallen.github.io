"""Measure how often the sheet comparison detects a planted difference."""
import csv
import importlib
from itertools import product
import numpy as np

import grid

prior = importlib.import_module("plant-chol-size")


def rows():
    source,pages,names,plants,g = next(prior.sample())
    assert source=="ZL"
    marks = prior.marks(pages,plants,False)
    options = np.array(list(product(*[[list(pages).index(q) for q in g[names[p]]] for p in marks])))
    true = np.array([list(pages).index(p) for p in marks])
    size = np.array(list(map(len,pages.values())),dtype=np.int64)
    n = size.sum()
    b = size[true].sum()
    den = size[options].sum(axis=1)
    assert (n,b,len(den))==(5832,608,16384)
    def compare(values):
        k = values.sum(axis=1)
        a = values[:,true].sum(axis=1)
        arr = sum(values[:,ix] for ix in options.T)
        # Compare a/b - (k-a)/(n-b) as fractions, including ties.
        lhs = (n*arr-k[:,None]*den)*(b*(n-b))
        rhs = (n*a-b*k)[:,None]*(den*(n-den))
        return (lhs>=rhs).sum(axis=1),a,k
    actual = np.array([[v.count("chol") for v in pages.values()]])
    tail,a,k = compare(actual)
    assert (tail[0],a[0],k[0])==(12334,14,135)
    rng = np.random.default_rng(772)
    for block in (1,4):
        for ratio in (1,2,3,4):
            p = np.full(len(pages),121/5224)
            p[true] *= ratio
            counts = rng.binomial(size//block,p,(2000,len(size)))*block
            counts += rng.binomial(1,p,(2000,len(size)))*(size%block)
            caught = weak = 0
            for sample in np.split(counts,50):
                tail,a,k = compare(sample)
                caught += int((20*tail<=len(den)).sum())
                weak += int(((n*a-b*k)<=n*14-b*135).sum())
            yield [block,ratio,len(counts),round(float(counts[:,true].sum(axis=1).mean()),6),
                   caught,round(caught/20,4),weak]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-chol-power.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("block ratio trials average caught percent weak".split())
        wr.writerows(data)
    for r in data:
        print(*r)
