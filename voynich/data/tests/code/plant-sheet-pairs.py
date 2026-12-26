"""Count exact matches within pages and between pages from a single sheet."""
from collections import Counter,defaultdict
from itertools import combinations
import csv
import importlib
import numpy as np
from statistics import mean
import grid

prior = importlib.import_module("plant-favorites-order")


def measure(counts):
    def within(c):
        n = sum(c.values())
        return sum(m*(m-1) for m in c.values())/(n*(n-1))
    def between(a,b):
        return sum(m*b[w] for w,m in a.items())/(sum(a.values())*sum(b.values()))
    a = mean(within(c) for c in counts)
    b = mean(between(c,d) for c,d in combinations(counts,2))
    return [a,b,a-b]


def shuffles(names):
    rng = np.random.default_rng(792)
    order = rng.random((4999,len(names))).argsort(axis=1)
    parts = defaultdict(list)
    for i,s in enumerate(names):
        parts[s[0]].append(i)
    groups = list(parts.values())
    ix = rng.random((4999,len(groups))).argsort(axis=1)
    bundles = np.array([[j for k in row for j in groups[k]] for row in ix])
    assert all(sorted(b)==list(range(len(names))) for b in bundles)
    return order,bundles,list(parts)


def diff(v):
    return v[...,-5:].mean(axis=-1)-v[...,:5].mean(axis=-1)


def rows():
    for src,seed,pages,names in prior.inputs():
        whole = Counter(w for ws in pages.values() for w in ws)
        top = min(whole,key=lambda w:(-whole[w],w))
        for skip in (None,top):
            sheets = defaultdict(list)
            for p,ws in pages.items():
                sheets[names[p]].append(Counter(w for w in ws if w!=skip))
            order,bundles,parts = shuffles(list(sheets))
            values = np.array([measure(items) for items in sheets.values()])*10000
            for label,v in zip(("Same","Different","Extra"),values.T):
                d = diff(v)
                other = {p:diff(v[[s[0]!=p for s in sheets]]) for p in parts}
                a = int((np.abs(diff(v[order]))>=abs(d)-1e-10).sum())
                b = int((np.abs(diff(v[bundles]))>=abs(d)-1e-10).sum())
                low,high = min(other,key=other.get),max(other,key=other.get)
                yield [src,seed,skip or "-",label,round(v[:5].mean(),6),round(v[-5:].mean(),6),
                       round(d,6),a,b,low,round(other[low],6),high,round(other[high],6)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-sheet-pairs.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial omit test early late gap sheet bundle least low most high".split())
        wr.writerows(data)
    for r in data[:18]:
        print(*r)
    for row in data[:6]:
        sub = [r[6] for r in data if r[1] and r[3]==row[3] and (r[2]=="-")==(row[2]=="-")]
        print(*row[2:4],round(mean(sub),3),sum(abs(d)>=abs(row[6]) for d in sub))
