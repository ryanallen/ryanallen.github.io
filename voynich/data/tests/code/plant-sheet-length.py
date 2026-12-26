"""Expected word matches after exchanges at the same length."""
from collections import Counter,defaultdict
from itertools import combinations
from statistics import mean
import csv
import importlib
import numpy as np
import grid

pairs = importlib.import_module("plant-sheet-pairs")


def by_size(counts,unit):
    total = sum(counts.values(),Counter())
    size = {w:unit(w) for w in total}
    lengths = {}
    for p,c in counts.items():
        r = Counter()
        for w,n in c.items():
            r[size[w]] += n
        lengths[p] = r
    places = sum(lengths.values(),Counter())
    equal = Counter()
    for w,n in total.items():
        equal[size[w]] += n*(n-1)
    rate = {k:equal[k]/(n*(n-1)) if n>1 else 0 for k,n in places.items()}
    def expected(p,q):
        c,d = lengths[p],lengths[q]
        return sum(n*(d[k]-(p==q))*rate[k] for k,n in c.items())/(sum(c.values())*(sum(d.values())-(p==q)))
    return expected


def rows():
    for src,seed,pages,names in pairs.prior.inputs():
        whole = Counter(w for ws in pages.values() for w in ws)
        top = min(whole,key=lambda w:(-whole[w],w))
        sheets = defaultdict(list)
        for p in pages:
            sheets[names[p]].append(p)
        order,bundles,_ = pairs.shuffles(list(sheets))
        for skip in (None,top):
            counts = {p:Counter(w for w in ws if w!=skip) for p,ws in pages.items()}
            real = np.array([pairs.measure([counts[p] for p in ps])[:2] for ps in sheets.values()])
            for label,unit in (("Typed",len),("Joined",lambda w:len(grid.currier_signs(w)))):
                expect = by_size(counts,unit)
                base = np.array([[mean(expect(p,p) for p in ps),
                                  mean(expect(p,q) for p,q in combinations(ps,2))] for ps in sheets.values()])
                for i,where in enumerate(("Same","Different")):
                    v = 10000*(real[:,i]-base[:,i])
                    d = pairs.diff(v)
                    a = int((np.abs(pairs.diff(v[order]))>=abs(d)-1e-10).sum())
                    b = int((np.abs(pairs.diff(v[bundles]))>=abs(d)-1e-10).sum())
                    yield [src,seed,skip or "-",label,where,
                           *[round(x,6) for x in (10000*pairs.diff(real[:,i]),10000*pairs.diff(base[:,i]),
                                                   v[:5].mean(),v[-5:].mean(),d)],a,b]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-sheet-length.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial omit size where raw expected early late gap sheet bundle".split())
        wr.writerows(data)
    for r in data[:24]:
        if r[2]!="-":
            sub = [t[9] for t in data if t[1] and t[2]!="-" and t[3:5]==r[3:5]]
            print(*r,sum(abs(d)>=abs(r[9]) for d in sub))
