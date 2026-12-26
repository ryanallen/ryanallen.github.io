"""Compare the two ends of the same pages before comparing sheet groups."""
from collections import defaultdict
import csv
import importlib
from itertools import product
import numpy as np
from statistics import mean
import grid

prior = importlib.import_module("plant-sheet-size")


def hits(words):
    return round(prior.share(words)*sum(map(len,words))/100)


def rows():
    signs = np.array(list(product([-1,1],repeat=10)))
    for src,seed,pages,names in prior.prior.inputs():
        sheets = defaultdict(list)
        for p in pages:
            sheets[names[p]].append(p)
        for rule in ("Four","Pair"):
            groups = [ps for ps in sheets.values() if len(ps)==4] if rule=="Four" else [
                prior.pair(ps) for ps in sheets.values()]
            n = len(groups)
            assert n==(16 if rule=="Four" else 20)
            order = np.random.default_rng(791).random((4999,n)).argsort(axis=1)
            for size in (36,18):
                overlap = sum(len(pages[p])<2*size for ps in groups for p in ps)
                assert size==36 or overlap==0
                d = np.array([hits([pages[p][-size:] for p in ps])-hits([pages[p][:size] for p in ps])
                              for ps in groups])
                early,late = d[:5].sum(),d[-5:].sum()
                gap = late-early
                flipped = signs @ np.r_[-d[:5],d[-5:]]
                shuffled = d[order[:,-5:]].sum(axis=1)-d[order[:,:5]].sum(axis=1)
                den = 5*size*len(groups[0])
                yield [src,seed,rule,size,n,overlap,den,early,late,gap,round(100*gap/den,6),
                       int((np.abs(shuffled)>=abs(gap)).sum()),int((np.abs(flipped)>=abs(gap)).sum())]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-sheet-ends.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial rule size sheets overlap words early late gap percent mixed reversed".split())
        wr.writerows(data)
    for r in data[:12]:
        print(*r)
    for rule in ("Four","Pair"):
        for size in (36,18):
            v = [r[10] for r in data if r[1] and r[2:4]==[rule,size]]
            a = next(r[10] for r in data if r[0]=="ZL" and r[2:4]==[rule,size])
            print(rule,size,mean(v),sum(abs(u)>=abs(a) for u in v))
