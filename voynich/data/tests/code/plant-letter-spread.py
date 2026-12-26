"""Measure how widely letter counts vary among equally long plant entries."""
from collections import Counter
from statistics import mean
import importlib
import csv
import numpy as np
import grid

prior = importlib.import_module("plant-book-reach")


def test(entries):
    assert len(entries)==60 and all(len(ws)==40 for ws in entries)
    words = [w for ws in entries for w in ws]
    counts = Counter(c for w in words for c in set(w) if c.isalpha())
    letters = sorted(c for c,v in counts.items() if 120<=v<=2280)
    x = np.array([[c in w for c in letters] for w in words],dtype=np.int8)
    def spread(a):
        return a.reshape(60,40,-1).sum(axis=1,dtype=np.int32).std(axis=0)
    actual = spread(x)
    rng = np.random.default_rng(803)
    mixed = np.array([spread(x[rng.permutation(len(x))]) for _ in range(999)])
    high = mixed.max(axis=1)
    for rank,i in enumerate(np.argsort(-actual,kind="stable"),1):
        yield [len(letters),rank,letters[i],counts[letters[i]],
               *[round(z,6) for z in (actual[i],np.median(actual),mixed[:,i].mean(),high.mean())],
               int((mixed[:,i]>=actual[i]-1e-9).sum()),int((high>=actual[i]-1e-9).sum())]


def rows():
    for src,seed,entries in prior.books():
        for part,sl in [("Start",slice(40)),("End",slice(-40,None))]:
            for r in test([ws[sl] for ws in entries]):
                yield [src,seed,part,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-spread.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial part choices rank letter hits spread middle mixed highest one any".split())
        wr.writerows(data)
    for r in data:
        if r[4]==1 and not r[1]:
            print(*r,*(sum(t[1]>0 and t[2]==r[2] and t[4]==1 and t[i]>=r[i] for t in data) for i in [7,8]))
    for source in ("Usual","Favorites"):
        for part in ("Start","End"):
            rs = [r for r in data if r[4]==1 and r[0]==source and r[2]==part]
            print(source,part,Counter(r[5] for r in rs),*(round(mean(r[i] for r in rs),4) for i in [7,8,12]))
