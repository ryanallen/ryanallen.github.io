"""Exchange one-use words between leaves as a unit, keeping the side."""
from collections import Counter,defaultdict
from itertools import product
import importlib
import csv
import numpy as np
import grid

home = importlib.import_module("plant-letter-home")
letters = home.letters
tests = ["All",*letters,"Trim"]


def compare(pages,names):
    groups = defaultdict(list)
    total = Counter(w for ws in pages.values() for w in ws)
    singles = defaultdict(lambda:defaultdict(list))
    profiles = {}
    for p,ws in pages.items():
        groups[names[p]].append(p)
        repeated = []
        for w in ws:
            v = [int(c in s) for s in (w,w[:-1]) for c in letters]
            if total[w]==1:
                singles[p][len(w)].append(v)
            else:
                repeated.append(v)
        assert repeated
        profiles[p] = (np.sum(repeated,axis=0),len(repeated))
    assert len(groups)==16
    for ps in groups.values():
        a,b,c,d = ps
        assert [p[-1] for p in ps]==list("rvrv")
        assert a[:-1]==b[:-1] and c[:-1]==d[:-1] and a[:-1]!=c[:-1]
        swap = dict(zip(ps,[c,d,a,b]))
        result = []
        for change in [False,True]:
            scores = []
            for p,q in product(ps[:2],ps[2:]):
                u,m = profiles[p]
                v,n = profiles[q]
                delta = u*n-v*m
                one = singles[swap[p] if change else p]
                two = singles[swap[q] if change else q]
                diffs = []
                for k in sorted(one.keys() & two.keys()):
                    diff = (np.array(one[k])[:,None,:]-np.array(two[k])[None,:,:])*delta
                    diffs.extend(diff.reshape(-1,len(delta)))
                if diffs:
                    full,trim = np.hsplit(np.array(diffs),2)
                    z = full.sum(axis=1,keepdims=True)
                    val = np.hstack((z,z-full,trim.sum(axis=1,keepdims=True)))
                    scores.append(50+50*np.sign(val).mean(axis=0))
            assert scores
            result.append(np.mean(scores,axis=0))
        yield result


def rows():
    bits = ((np.arange(65536)[:,None]>>np.arange(16))&1).astype(float)
    for src,seed,pages,names in home.cases():
        sizes = Counter(names[p] for p in pages)
        subset = {p:ws[-36:] for p,ws in pages.items() if sizes[names[p]]==4}
        x = np.array(list(compare(subset,names)))
        a,b = x[:,0],x[:,1]
        actual = a.mean(axis=0)
        mixes = actual+bits@((b-a)/16)
        left = (a.sum(axis=0)-a)/15
        high = mixes.max(axis=1)
        for i,test in enumerate(tests):
            yield [src,seed,test,*[round(t,6) for t in (actual[i],mixes[:,i].mean(),left[:,i].min(),left[:,i].max())],
                   int((a[:,i]>b[:,i]+1e-9).sum()),int((mixes[:,i]>=actual[i]-1e-9).sum()),
                   int((high>=actual[i]-1e-9).sum())]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-exchange.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial rule actual mixed low high wins same any".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and (r[0]=="ZL" or r[2] in ("All","y","Trim")):
            sims = [t[3] for t in data if t[1] and t[2]==r[2]]
            print(*r,round(np.mean(sims),3),sum(s>=r[3] for s in sims))
