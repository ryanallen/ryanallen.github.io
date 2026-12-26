"""Test the placement of rare words without close spelling matches."""
from collections import Counter,defaultdict
from itertools import product
from statistics import mean
import importlib
import csv
import numpy as np
from rapidfuzz.distance.Levenshtein import distance
import grid

apart = importlib.import_module("plant-letter-apart")


def measure(pages,names):
    total = Counter(w for ws in pages.values() for w in ws)
    vec = {w:np.array([int(c in w) for c in apart.letters]) for w in total}
    singles,refs = {},{}
    groups = defaultdict(list)
    for p,ws in pages.items():
        groups[names[p]].append(p)
        singles[p] = [w for w in ws if total[w]==1]
        refs[p] = [w for w in ws if total[w]>1]
    rng = np.random.default_rng(827)
    sheets = []
    allpairs = kept = 0
    for ps in groups.values():
        sides = []
        for p,q in product(ps[:2],ps[2:]):
            scores = []
            for u,v in product(singles[p],singles[q]):
                if len(u)!=len(v):
                    continue
                allpairs += 1
                def clue(page):
                    gaps = np.array([min(distance(u,w,score_cutoff=2),distance(v,w,score_cutoff=2))
                                     for w in refs[page]])
                    val = np.array([vec[w]@(vec[u]-vec[v]) for w in refs[page]])
                    if not (gaps>2).any():
                        return None
                    a = [val.sum()]
                    b = [len(val)]
                    order = rng.random((49,len(val))).argsort(axis=1)
                    for k in (1,2):
                        use = gaps>k
                        n = int(use.sum())
                        a.append(val[use].sum())
                        a.extend(val[order[:,:n]].sum(axis=1))
                        b.extend([n]*50)
                    return np.array(a),np.array(b)
                x,y = clue(p),clue(q)
                if x is None or y is None:
                    continue
                kept += 1
                wins = np.sign(x[0]*y[1]-y[0]*x[1])
                scores.append(50+50*wins)
            if scores:
                sides.append(np.mean(scores,axis=0))
        if sides:
            sheets.append(np.mean(sides,axis=0))
    arr = np.stack(sheets)
    for k,i in [(1,1),(2,51)]:
        actual = arr[:,i]
        random = arr[:,i+1:i+50]
        drop = random.mean(axis=1)-actual
        left = (drop.sum()-drop)/(len(drop)-1)
        yield [k,len(arr),allpairs,kept,*[round(v,6) for v in (arr[:,0].mean(),actual.mean(),random.mean(),
               drop.mean(),min(left),max(left))],int((random.mean(axis=0)<=actual.mean()+1e-9).sum())]


def rows():
    for src,seed,pages,names in apart.cases(range(827000,828200,100)):
        for r in measure(apart.select(pages,names),names):
            yield [src,seed,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-close.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial steps sheets pairs used full left mixed cost low high matches".split())
        wr.writerows(data)
    for r in data:
        if not r[1]:
            print(*r,*(sum(t[1]>0 and t[2]==r[2] and t[i]>=r[i] for t in data) for i in (7,9)))
