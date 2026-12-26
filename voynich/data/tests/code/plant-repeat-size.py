"""Count repeated neighbors on the same page by the lengths of both words."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

both = importlib.import_module("plant-both-short")


def counts(words):
    pairs = Counter()
    for (p,line,i),u in words.items():
        before = words.get((p,line,i-1))
        if before is not None:
            pairs[p,before,u] += 1
    def tiny(u):
        return len(both.bank.clips.signs(u))<=2
    by = [0]*4
    for (_,a,b),n in pairs.items():
        if n>1:
            by[tiny(a)+2*tiny(b)] += n-1
    return [sum(by),sum(by[1:]),*by]


def rows():
    ends = both.ends
    t,w,score = ends.visitor.context()
    def trial(job):
        on,rule,seed = job
        words = ends.warm.generate(dict(t,on=on),seed,rule,w,both.code) if seed else w
        c = counts(words)
        assert c[0]==score(words)[6]
        return [int(on),rule,seed,*c]
    yield trial((False,"Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(on,r,646000+100*j) for j in range(16)
                                   for on in (False,True) for r in ("Usual","Short")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-repeat-size.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("extra rule seed total any neither first last both".split())
        wr.writerows(data)
    print(data[0])
    for j in range(1,5):
        a = np.array([r[3:] for r in data[j::4]])
        err = a-data[0][3:]
        print(j,a.mean(0),abs(err).mean(0),np.sum(err>0,axis=0))
