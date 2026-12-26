"""Compare spellings of equally many short words at the same lengths."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

inner = importlib.import_module("plant-inner")
ends = inner.ends


def rows():
    t,w,_ = ends.visitor.context()
    vocab = set(w.values())
    keys = [(p[0],l,i) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
            for n,_,_,g,l in ls for i in range(1,n-1)
            if i not in g and i+1 not in g and (p[0],l,i) in w]
    assert len(keys)==3425
    def counts(ws,size):
        return Counter(ws[k] for k in keys if len(inner.bank.clips.signs(ws[k]))==size)

    def trial(seed):
        books = [w]+[ends.warm.generate(dict(t,on=False),seed,r,w,inner.code)
                    for r in ["Usual","Short"]]
        res = []
        for size in (1,2):
            cs = [counts(ws,size) for ws in books]
            kinds = sorted(set().union(*cs))
            m = min(sum(c.values()) for c in cs)
            assert m>0
            rng = np.random.default_rng(seed+size)
            def sample(c):
                a = np.array([c[k] for k in kinds])
                if a.sum()==m:
                    return np.tile(a,(199,1))
                return rng.multivariate_hypergeometric(a,m,size=199)
            ref = sample(cs[0])
            for name,c in zip(("Usual","Short"),cs[1:],strict=True):
                changed = abs(sample(c)-ref).sum(axis=1)/(2*m)
                unseen = sum(n for k,n in c.items() if k not in vocab)
                res.append([seed,size,name,sum(cs[0].values()),sum(c.values()),m,
                            round(100*changed.mean(),6),unseen,round(100*unseen/sum(c.values()),6)])
        return res
    with ThreadPoolExecutor(3) as pool:
        for result in pool.map(trial,[631000+j*100 for j in range(16)]):
            yield from result


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-equal-size.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed size rule real fake sample changes unseen percent".split())
        wr.writerows(data)
    for i in (0,2):
        a,b = (np.array([r[3:] for r in data[j::4]]) for j in (i,i+1))
        print(i,a.mean(0),b.mean(0),np.sum(b<a,axis=0),np.sum(a==b,axis=0))
