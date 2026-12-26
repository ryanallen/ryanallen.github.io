"""Repeat both ways of weighting plant pages on fresh invented books."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

exact = importlib.import_module("plant-exact")
both = exact.both
other = both.other


def rows():
    t,w,s = other.long.layout()
    t,w,s = other.warm.subset(t,"Plants",w,s)
    pages = [(p[0],p[1]) for p in t["pages"][2:]]

    def measure(rule, seed, words):
        x = exact.measure(words,pages)
        a = both.prior.assess(words,pages,s)
        assert np.isclose(x[2],a[6])
        return [rule, seed, *x, a[2],a[5],*a[7:]]
    yield measure("Book","-",w)

    def trial(pair):
        seed,rule = pair
        return measure(rule,seed,other.warm.generate(t,seed,rule,w,both.node))

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(572000+i,rule) for i in range(48) for rule in both.rules])


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-trial.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed page sheet total oldp olds local pairs length common".split())
        for row in data:
            wr.writerow([round(float(v),7) if isinstance(v,float) else v for v in row])
    print(data[0])
    v = {rule:np.array([r[2:] for r in data if r[0]==rule]) for rule in both.rules}
    for rule,x in v.items():
        print(rule,np.median(x,0).round(5))
        print("Sheet closer",(abs(v["Sheet"]-data[0][2:]) < abs(x-data[0][2:])).sum(0))
