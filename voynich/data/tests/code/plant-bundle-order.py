"""Count decreases among all pairs of nine bundles, allowing either direction."""
from collections import Counter,defaultdict
import csv
import importlib
import numpy as np
import grid

prior = importlib.import_module("plant-favorites-order")
test = importlib.import_module("plant-leaf-search")


def rows():
    order = np.random.default_rng(798).random((9999,9)).argsort(axis=1)
    i,j = np.triu_indices(9,1)
    sign = np.sign(order.argsort(axis=1)[:,j]-order.argsort(axis=1)[:,i]).astype(np.int16)
    for src,seed,pages,names in prior.inputs():
        bundles = defaultdict(Counter)
        for p,ws in pages.items():
            bundles[names[p][0]].update(ws)
        assert "".join(bundles)=="ABCDEFGOQ"
        words = test.choices(pages)
        if seed:
            words = words[:35]
            if len(words)<35:
                counts = Counter(w for ws in pages.values() for w in set(ws))
                other = sorted(set(counts)-set(words),key=lambda w:(-counts[w],w))
                words.extend(other[:35-len(words)])
            assert len(words)==35
        if not seed:
            assert {"chor","chol"}<=set(words)
        sizes = np.array([sum(c.values()) for c in bundles.values()])
        x = np.array([[c[w] for w in words] for c in bundles.values()])
        delta = np.sign(x[i]*sizes[j,None]-x[j]*sizes[i,None]).astype(np.int16)
        real = delta.sum(axis=0)
        shuffled = abs(sign@delta)
        for h in range(3):
            y = x[order[h]]
            k = sizes[order[h]]
            assert np.array_equal(abs(np.sign(y[i]*k[j,None]-y[j]*k[i,None]).sum(axis=0)),shuffled[h])
        best = shuffled.max(axis=1)
        rank = np.argsort(-abs(real),kind="stable")
        for num,k in enumerate(rank,1):
            if seed and num!=1:
                break
            score = abs(real[k])
            yield [src,seed,len(words),num,words[k],int((delta[:,k]>0).sum()),int((delta[:,k]==0).sum()),
                   (real[k]+36)/2,int((shuffled[:,k]>=score).sum()),int((best>=score).sum()),
                   " ".join(map(str,x[:,k]))," ".join(map(str,sizes))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-bundle-order.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial choices rank word down ties score single any hits totals".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and (r[3]==1 or r[4] in ("chor","chol")):
            print(*r)
    print("as far",sum(abs(r[7]-18)>=abs(data[0][7]-18) for r in data if r[1]),len(data))
    print("candidate counts",min(r[2] for r in data if r[1]),max(r[2] for r in data if r[1]))
