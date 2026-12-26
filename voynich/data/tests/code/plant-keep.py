"""Keep a few spellings where they are and mix everything else."""
from collections import Counter, defaultdict
import csv
import importlib

import grid
import numpy as np

stock = importlib.import_module("plant-stock")
four = stock.four


def contribution(x,n):
    diff = Counter()
    for group in x.reshape(-1,4,40):
        for row in group:
            diff.update(set(row))
        for w,v in Counter(group.ravel()).items():
            diff[w] -= 4*(1-stock.miss[v])
    return {w:v/n for w,v in diff.items()}


def change(x):
    trials,n,k = x.shape
    assert k==40 and n%4==0
    distinct = (np.count_nonzero(np.diff(np.sort(x,axis=2),axis=2),axis=2)+1).mean(1)
    ordered = np.sort(x.reshape(-1,160),axis=1)
    cut = np.ones(ordered.shape,dtype=bool)
    cut[:,1:] = ordered[:,1:]!=ordered[:,:-1]
    idx = np.flatnonzero(cut)
    counts = np.diff(idx,append=ordered.size)
    after = np.add.reduceat(1-stock.miss[counts], np.flatnonzero(idx%160==0)).reshape(trials,-1).mean(1)
    return distinct-after


def scores(label,chapters):
    parts = [c[:40] for c in chapters if len(c)>=40]
    n = len(parts)//4*4
    words = sorted(set(w for c in parts[:n] for w in c))
    code = {w:i for i,w in enumerate(words)}
    x = np.array([[code[w] for w in c] for c in parts[:n]],dtype=np.int32)
    counts = Counter(x.ravel())
    diff = contribution(x,n)
    actual = change(x[None])[0]
    assert np.isclose(actual,sum(diff.values()))
    assert np.isclose(actual,stock.score(parts,False)[1])
    rng = np.random.default_rng(571)
    for how,order in [("Gain",sorted(diff,key=lambda w:(-round(diff[w],10),w))),
                      ("Loss",sorted(diff,key=lambda w:(round(diff[w],10),w))),
                      ("Common",sorted(diff,key=lambda w:(-counts[w],w)))]:
        for m in (2,5):
            fixed = order[:m]
            loose = ~np.isin(x,fixed)
            out = []
            for i in range(10):
                v = np.tile(x,(100,1,1))
                v[:,loose] = rng.permuted(v[:,loose],axis=1)
                assert np.array_equal(np.sort(v[0].ravel()),np.sort(x.ravel()))
                out.extend(change(v))
            low,high = np.quantile(out,[.025,.975])
            yield [label,how,m,", ".join(words[j] for j in fixed),int((~loose).sum()),
                   actual,np.mean(out),low,high,int((np.array(out)>=actual-1e-10).sum())]


def rows():
    (_,latin),(_,german) = list(four.endings.herbals())
    for name,entries in [("Latin",latin),("German",german),("Body",list(map(four.strip_head,german)))]:
        yield from scores(name,entries)
    t,w,s = four.other.long.layout()
    t,w,_ = four.other.warm.subset(t,"Plants",w,s)
    by = defaultdict(list)
    for (p,l,i),word in w.items():
        by[p].append(word)
    yield from scores("Voynich",[by[p[0]] for p in t["pages"][2:]])
    for m in [2,4,5]:
        x = np.arange(76*40).reshape(76,40)
        x[:,:m] = np.arange(m)
        result = change(x[None])[0]
        assert np.isclose(result,m*stock.miss[4])
        yield ["Invented","Once",m,"-",76*m,result,"-","-","-","-"]


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-keep.tsv").open("w",encoding="utf8",newline="") as out:
        wr = csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("rule kept n words fixed change mean low high count".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
            print(*row)
