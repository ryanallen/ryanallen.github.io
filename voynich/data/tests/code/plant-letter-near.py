"""Use the same target word pairs with closer and farther clues."""
import csv
import importlib
from collections import Counter,defaultdict
from itertools import product
import numpy as np
import grid

apart = importlib.import_module("plant-letter-apart")


def measure(pages,names):
    total = Counter(w for ws in pages.values() for w in ws)
    vec = {w:np.array([int(c in w) for c in apart.letters]) for w in total}
    groups = defaultdict(list)
    for p in pages:
        groups[names[p]].append(p)
    results = []
    for ps in groups.values():
        both = []
        for direction in (1,-1):
            profiles,singles = {},{}
            for p in ps:
                ws = pages[p][::direction]
                singles[p] = [w for w in ws[:12] if total[w]==1]
                near,far = [[vec[w] for w in part if total[w]>1] for part in (ws[12:24],ws[24:])]
                k = min(len(near),len(far),6)
                if k:
                    profiles[p] = np.stack((sum(near[:k]),sum(far[:k]))),k
            scores = []
            for p,q in product(ps[:2],ps[2:]):
                if p not in profiles or q not in profiles:
                    continue
                x = [vec[u]-vec[v] for u in singles[p] for v in singles[q] if len(u)==len(v)]
                if not x:
                    continue
                a,m = profiles[p]
                b,n = profiles[q]
                scores.append(50+50*np.sign(np.array(x)@(a*n-b*m).T).mean(axis=0))
            if scores:
                both.append(np.mean(scores,axis=0))
        if len(both)==2:
            results.append(both)
    a,b = np.array(results).transpose(1,0,2)
    for label,x in [("First",a),("Last",b),("Both",(a+b)/2)]:
        gap = x[:,0]-x[:,1]
        trials = np.array([0.])
        for d in gap:
            trials = np.concatenate((trials+d,trials-d))
        left = (gap.sum()-gap)/(len(gap)-1)
        yield [label,len(gap),*[round(z,6) for z in (*x.mean(axis=0),gap.mean(),min(left),max(left))],
               int((gap>1e-9).sum()),len(trials),int((trials>=gap.sum()-1e-9).sum())]


def rows():
    for src,seed,pages,names in apart.cases(range(819000,820200,100)):
        for r in measure(apart.select(pages,names),names):
            yield [src,seed,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-near.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial target sheets near far difference low high wins ways matches".split())
        wr.writerows(data)
    for r in data:
        if not r[1]:
            print(*r,*(sum(t[0]==k and t[2]==r[2] and t[6]>=r[6] for t in data) for k in ("Usual","Page")))
