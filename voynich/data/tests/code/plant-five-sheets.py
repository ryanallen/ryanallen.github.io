"""Recount one-use words for every group of five complete sheets."""
from collections import defaultdict
from itertools import combinations,product
from random import Random
import importlib
import csv
import numpy as np
import grid

apart = importlib.import_module("plant-letter-apart")


def scores(pages,names,choices):
    groups = defaultdict(list)
    for p in pages:
        groups[names[p]].append(p)
    keys = sorted(groups)
    words = sorted({w for ws in pages.values() for w in ws})
    ix = {w:i for i,w in enumerate(words)}
    vector = np.array([[int(c in w) for c in apart.letters] for w in words])
    sizes = np.array(list(map(len,words)))
    ids = {p:np.array([ix[w] for w in ws]) for p,ws in pages.items()}
    n = np.stack([np.bincount(np.concatenate([ids[p] for p in groups[s]]),minlength=len(words)) for s in keys])
    incidence = np.array([[int(s in batch) for s in keys] for batch in choices])
    one = (incidence@n)==1
    result = np.zeros(len(choices))
    for j,s in enumerate(keys):
        keep = np.flatnonzero(incidence[:,j])
        if not len(keep):
            continue
        ps = groups[s]
        assert [p[-1] for p in ps]==list("rvrv")
        singles,rate,count = {},{},{}
        mask = one[keep]
        for p in ps:
            singles[p] = mask[:,ids[p]]
            rep = (~singles[p]).astype(int)
            rate[p] = rep@vector[ids[p]]
            count[p] = rep.sum(axis=1,keepdims=True)
            assert count[p].min()>0
        full = np.zeros(len(keep))
        num = np.zeros(len(keep))
        for p,q in product(ps[:2],ps[2:]):
            i,k = np.where(sizes[ids[p]][:,None]==sizes[ids[q]][None,:])
            eligible = singles[p][:,i]&singles[q][:,k]
            delta = rate[p]*count[q]-rate[q]*count[p]
            diff = delta@(vector[ids[p][i]]-vector[ids[q][k]]).T
            m = eligible.sum(axis=1)
            full += 50*np.sum(eligible*np.sign(diff),axis=1)/np.maximum(m,1)
            num += m>0
        assert num.min()>0
        result[keep] += (50+full/num)/5
    return result


def direct(pages,names,draw):
    data = {p:ws for p,ws in pages.items() if names[p] in draw}
    return apart.score(dict(apart.sheets(data,names,0)))[1]


def rows():
    rng = Random(828)
    for src,seed,pages,names in apart.cases(range(828000,829200,100)):
        sub = apart.select(pages,names)
        keys = sorted({names[p] for p in sub})
        choices = [sorted(rng.sample(keys,5))] if seed else list(combinations(keys,5))
        v = scores(sub,names,choices)
        for i in {0,len(v)-1}:
            assert abs(v[i]-direct(sub,names,choices[i]))<1e-6
        for i,draw in enumerate(choices):
            yield [src,seed," ".join(draw),round(v[i],6)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-five-sheets.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial sheets right".split())
        wr.writerows(data)
    with (grid.ROOT/"meaning/plant-letter-second.tsv").open(encoding="utf8") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            if r["section"]=="Plants" and r["trial"]=="0":
                real = [t[3] for t in data if t[0]==r["source"]]
                fake = [t[3] for t in data if t[1]]
                print(r["source"],r["right"],len(real),np.percentile(real,[5,50,95]),
                      sum(x<=float(r["right"]) for x in real),np.median(fake),sum(x>=np.median(real) for x in fake))
