"""Compare short word shares across working sheets and draws from the fake counts."""
from collections import defaultdict
import csv
import importlib

import grid
import numpy as np

final = importlib.import_module("plant-final")


def places(t,w):
    sheets = defaultdict(list)
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        for _,_,_,g,l in ls:
            for i in g:
                k = (p[0],l,i-1)
                if i>1 and k in w:
                    sheets[p[1]].append(k)
    assert sum(map(len,sheets.values()))==378 and all(sheets)
    keys = [sheets[s] for s in sorted(sheets)]
    rng = np.random.default_rng(622000)
    mask = rng.random((999,len(keys))).argsort(axis=1)<len(keys)//2
    return keys,mask


def profile(a,b):
    x = a/a.sum(axis=1,keepdims=True)
    y = b/b.sum(axis=1,keepdims=True)
    d = 100*(x-y)
    return np.array([np.abs(d).sum(axis=1)/2,np.abs(d[:,:2].sum(axis=1)),
                     np.abs(d[:,-1]),np.abs(d[:,2])]).mean(axis=1)


def rows():
    t,w,_ = final.ends.visitor.context()
    keys,mask = places(t,w)
    counts = []
    for group in keys:
        c = final.clips.inventory(w[k] for k in group)
        counts.append([c["dy"],c["sy"],len(group)-c["dy"]-c["sy"]-c["*"],c["*"]])
    full = np.sum(counts,axis=0)
    left = mask.astype(int)@counts
    right = full-left
    print(len(keys),full, left.sum(1).min(),left.sum(1).max())
    yield ["Sheets",0,*profile(left,right)]
    with (grid.ROOT/"meaning/plant-final.tsv").open(encoding="utf8") as fp:
        for row in csv.DictReader(fp,delimiter="\t"):
            seed,n,d,s = (int(row[k]) for k in ("seed","tiny","dy","sy"))
            p = np.array([d,s,n-d-s,378-n])
            if seed==0:
                assert np.array_equal(p,full)
            rng = np.random.default_rng(622001+seed)
            draws = rng.multinomial(right.sum(axis=1),p/378)
            yield [row["rule"] if seed else "Pooled",seed,*profile(left,draws)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-halves.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed all both tiny other".split())
        for row in data:
            wr.writerow([*row[:2],*np.round(row[2:],6)])
    for r in dict.fromkeys(x[0] for x in data):
        a = np.array([x[2:] for x in data if x[0]==r])
        print(r,a.mean(0).round(4),a.min(0).round(3),a.max(0).round(3))
