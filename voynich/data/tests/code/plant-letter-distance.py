"""Compare near and distant clues using the same number of words."""
from collections import Counter,defaultdict
from itertools import product
from statistics import mean
import importlib
import csv
import grid
import numpy as np

prior = importlib.import_module("plant-letter-apart")


def score(pages,names):
    total = Counter(w for ws in pages.values() for w in ws)
    groups = defaultdict(list)
    for p in pages:
        groups[names[p]].append(p)
    rng = np.random.default_rng(822)
    nr = 199
    def parts(ws):
        copies = np.arange(36)
        order = np.vstack([copies,copies,copies,rng.random((nr,36)).argsort(axis=1)])
        first,last = order[:,:15].copy(),order[:,-15:].copy()
        last[1] = copies[15:30]
        first[2] = copies[6:21]
        return np.vstack((first,last)),np.vstack((last,first))
    parts_by = {p:parts(ws) for p,ws in pages.items()}
    def prepare(p):
        ws = pages[p]
        ref,target = parts_by[p]
        letters = np.array([[int(c in w) for c in prior.letters] for w in ws])
        common = np.array([int(total[w]>1) for w in ws])
        rare = np.flatnonzero(common==0)
        chosen = (target[:,:,None]==rare[None,None,:]).any(axis=1)
        return (letters[rare],np.array([len(ws[i]) for i in rare]),chosen,
                (letters*common[:,None])[ref].sum(axis=1),common[ref].sum(axis=1))
    values = {p:prepare(p) for p in pages}
    valid = []
    for ps in groups.values():
        sums,count = np.zeros((2,2*(nr+3)))
        for p,q in product(ps[:2],ps[2:]):
            x,l,u,a,m = values[p]
            y,k,v,b,n = values[q]
            i,j = np.where(l[:,None]==k[None,:])
            if not len(i):
                continue
            can = (u[:,i]&v[:,j]) & ((m*n)>0)[:,None]
            votes = np.sign((a*n[:,None]-b*m[:,None])@(x[i]-y[j]).T)*can
            sums += 50*(votes.sum(axis=1)/np.maximum(1,can.sum(axis=1))+1)*can.any(axis=1)
            count += can.any(axis=1)
        if count.min()>0:
            valid.append((sums/count).reshape(2,nr+3))
    assert valid
    both = np.stack(valid)
    assert np.isfinite(both).all()
    for label,x in (("Last",both[:,0]),("First",both[:,1]),("Both",both.mean(axis=1))):
        values = x.mean(axis=0)
        far = values[0]
        near = values[1:3].mean()
        mixed = values[3:]
        yield [label,len(groups),len(both),*[round(t,6) for t in (far,near,near-far,mixed.mean(),mixed.mean()-far)],
               int((mixed<=far+1e-9).sum()),int((mixed<=near+1e-9).sum())]


def rows():
    for src,seed,pages,names in prior.cases(range(819000,820200,100)):
        for r in score(prior.select(pages,names),names):
            yield [src,seed,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-distance.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial test sheets kept far near gain mixed drop low close".split())
        wr.writerows(data)
    print(Counter(r[4] for r in data))
    for r in data:
        if not r[1]:
            print(*r,*(sum(t[1]>0 and t[2]==r[2] and t[i]>=r[i] for t in data) for i in [7,9]))
