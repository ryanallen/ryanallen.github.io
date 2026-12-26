"""Separate how often a little word turns up and how often it has a y."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

around = importlib.import_module("plant-around")
warm = around.warm


def rows():
    t,w,_ = around.tiny.context()
    gaps = around.check.marks(t,w)
    real = around.layouts(t,gaps,0)
    loc = [(p[0],l,n) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
           for n,_,_,_,l in ls if n>=3]
    mid = [(p,l,j) for p,l,n in loc for j in range(1,n-1) if (p,l,j) in w]
    rng = random.Random(589)
    index = {k:j for j,k in enumerate(mid)}
    marks = np.zeros((1000,len(mid)),dtype=bool)
    for p,l,n in loc:
        b = gaps.get((p,l),[])
        if not b:
            continue
        for i in range(1000):
            for j in b if not i else rng.sample(range(1,n),len(b)):
                if (p,l,j-1) in index:
                    marks[i,index[p,l,j-1]] = True
    assert marks[0].sum()==378

    def report(words,seed):
        for x in "srl":
            both = [j for j,k in enumerate(mid) if words[k] in (x,x+"y")]
            added = [j for j in both if words[mid[j]]==x+"y"]
            pairs = marks[:,both].sum(1)
            ends = marks[:,added].sum(1)
            yield [seed,x,len(both),len(added),pairs[0],ends[0],len(both)-pairs[0],len(added)-ends[0],
                   pairs[1:].mean(),ends[1:].mean(),(pairs[1:]>=pairs[0]).sum(),(ends[1:]>=ends[0]).sum()]

    yield from report(w,0)

    def one(seed):
        return list(report(warm.generate(real,seed,"",w,around.tiny.size.node),seed))

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(one,range(589000,589016)):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-tail.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed sign words y near nearby away awayy mix mixy high highy".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for x in "srl":
        a = np.array([r[2:] for r in data if r[1]==x],dtype=float)
        print(x,a[0],a[1:].mean(0).round(4),a[1:,:4].min(0),a[1:,:4].max(0))
