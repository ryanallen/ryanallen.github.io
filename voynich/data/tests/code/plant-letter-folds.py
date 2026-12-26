"""Match leaves across folds by letter rates within the same gathering."""
from collections import Counter, defaultdict
from itertools import permutations, product
import importlib
import csv
import numpy as np
import grid

prior = importlib.import_module("plant-favorites-order")


def roster(pages,names):
    by = defaultdict(list)
    for p in pages:
        by[names[p]].append(p)
    groups = defaultdict(list)
    for sheet,ps in sorted(by.items()):
        if len(ps)!=4:
            continue
        a,b,c,d = ps
        assert a[:-1]==b[:-1] and c[:-1]==d[:-1] and int(a[1:-1])<int(c[1:-1])
        groups[sheet[0]].append((pages[a]+pages[b],pages[c]+pages[d]))
    return {k:v for k,v in groups.items() if len(v)>1}


def compare(groups,letters,adjust):
    def rate(ws):
        return np.array([sum(c in w for w in ws) for c in letters],float)/len(ws)
    bins = defaultdict(list)
    for group in groups.values():
        for pair in group:
            for ws in pair:
                for w in ws:
                    bins[len(grid.currier_signs(w))].append(w)
    baseline = {k:rate(ws) for k,ws in bins.items()}
    def value(ws):
        if not adjust:
            return rate(ws)
        return rate(ws)-np.mean([baseline[len(grid.currier_signs(w))] for w in ws],axis=0)
    n = sum(map(len,groups.values()))
    same,other,ways = [],[],[]
    for pairs in groups.values():
        k = len(pairs)
        x,y = (np.array([value(ws) for ws in side]) for side in zip(*pairs))
        d = 100*np.abs(x[:,None]-y[None,:])
        perm = np.array(list(permutations(range(k))))
        score = d[np.arange(k),perm].sum(axis=1)
        same.append(score[0])
        other.append((d.sum(axis=(0,1))-score[0])/(k-1))
        ways.append(((d.sum(axis=(0,1))-score)/(k-1)-score)/n)
    gain = np.array([sum(p) for p in product(*ways)])
    assert np.allclose(gain.mean(axis=0),0)
    best = gain.max(axis=1)
    for place,i in enumerate(np.argsort(-gain[0],kind="stable"),1):
        yield [n,len(letters),place,letters[i],
               *[round(z,6) for z in (sum(same)[i]/n,sum(other)[i]/n,gain[0,i])],
               len(gain),int((gain[:,i]>=gain[0,i]-1e-9).sum()),int((best>=gain[0,i]-1e-9).sum())]


def rows():
    for src,seed,pages,names in prior.inputs():
        n = sum(map(len,pages.values()))
        freq = Counter(c for ws in pages.values() for w in ws for c in set(w))
        letters = sorted(c for c,v in freq.items() if .05*n<=v<=.95*n)
        groups = roster(pages,names)
        assert list(map(len,groups.values()))==[3,2,4,2,2]
        for mode in ("Raw","Length"):
            for r in compare(groups,letters,mode=="Length"):
                if not seed or r[2]==1 or r[3]=="e":
                    yield [src,seed,mode,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-folds.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial test sheets choices rank letter same other gain mixes one best".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and (r[5]==1 or r[6]=="e"):
            print(*r,sum(t[1]>0 and t[2]==r[2] and t[5]==1 and t[9]>=r[9] for t in data))
