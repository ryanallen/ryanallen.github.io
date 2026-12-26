"""Compare matching pairs of neighbors with random orders of the same page."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import permutations
from math import comb, perm

import grid
import numpy as np

warm = importlib.import_module("first-warm")
long = warm.long


def exact(values, edge):
    n = len(values)
    overlap = int((np.diff(edge)==1).sum())
    disjoint = comb(len(edge), 2) - overlap
    c = list(map(int, np.bincount(values)))
    twice = [perm(v, 2) for v in c]
    # In AA AA all four slots need the same word. In AB AB choose two of each.
    four = sum(perm(v, 4) for v in c) + sum(twice)**2 - sum(v*v for v in twice)
    return (overlap * sum(perm(v, 3) for v in c) / max(1, perm(n, 3)),
            disjoint * four / max(1, perm(n, 4)))


def count(values, edge):
    # Labels are numbered locally from zero on each page.
    a = values[:,edge]
    b = values[:,edge+1]
    overlap = ((a[:,:-1]==b[:,:-1]) & (b[:,:-1]==b[:,1:]) & (np.diff(edge)==1)).sum(axis=1)
    pairs = np.sort(a*values.shape[1]+b, axis=1)
    repeats = (np.diff(pairs,axis=1)==0).sum(axis=1)
    matches = repeats.copy()
    for i in range(2,len(edge)):
        more = (pairs[:,i:]==pairs[:,:-i]).sum(axis=1)
        if not more.any():
            break
        matches += more
    return np.column_stack((repeats, overlap, matches-overlap))


def check():
    for text in ("aa", "aaaa", "ababa", "aaabbb", "aaaaab", "axbacc"):
        v = np.unique(list(text),return_inverse=True)[1]
        for edge in (np.arange(len(v)-1), np.array([0,len(v)-2]) if len(v)>3 else np.array([0])):
            m = count(np.array(list(permutations(v))),edge)
            assert np.allclose(m[:,1:].mean(axis=0),exact(v,edge))
    assert count(np.array([[1,1,1,1]]), np.arange(3)).tolist()==[[2,2,1]]


def score(words, seed):
    grouped = defaultdict(dict)
    for (p,l,i), w in words.items():
        grouped[p][l,i] = w
    rng = np.random.default_rng(seed)
    obs, mean, null = [], [], np.zeros((1000,3),dtype=int)
    for p,page in sorted(grouped.items()):
        keys = sorted(page)
        edge = np.array([j for j,(l,i) in enumerate(keys) if (l,i+1) in page], dtype=int)
        values = np.unique([page[k] for k in keys],return_inverse=True)[1]
        obs.append(count(values[None,:],edge)[0])
        mean.append(exact(values,edge))
        null += count(rng.permuted(np.tile(values,(1000,1)),axis=1),edge)
    total = np.sum(obs,axis=0)
    expected = np.sum(mean,axis=0)
    hits = total[1:].sum()
    rands = null[:,1:].sum(axis=1)
    drop = np.argmax(np.array(obs)[:,1:].sum(axis=1))
    left = hits-sum(obs[drop][1:])
    rest = expected.sum()-sum(mean[drop])
    return [total[0], *total[1:], *expected, hits, expected.sum(), rands.mean(),
            (rands>=hits).sum(), left, rest, null[:,0].mean(), (null[:,0]>=total[0]).sum()]


def rows():
    tables, real, starts = long.layout()
    t, w, s = warm.subset(tables, "Plants", real, starts)
    assert len(s) == 141 and len(t["pages"]) == 80
    yield ["Book","-",*score(w,546)]
    js = warm.display_code(long.node)
    key = "new Writer(T,seed+index)"
    assert js.count(key)==1

    def trial(args):
        seed, both = args
        active = "new Writer(T,seed+index,{longStart:true,secondTurn:true})" if both else key
        out = warm.generate(t,seed,"Usual",w,js.replace(key,active))
        return ["Both" if both else "Usual",seed,*score(out,seed+both)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(546000+i*100,b) for i in range(8) for b in (False,True)])


if __name__=="__main__":
    check()
    data = list(rows())
    with (grid.ROOT / "meaning/pair-order.tsv").open("w",encoding="utf8",newline="") as out:
        wr = csv.writer(out, delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed repeats overlap apart three four matches expected shuffled high left rest shuffledrep highrep".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    for rule in ("Book","Usual","Both"):
        nums = np.array([row[2:] for row in data if row[0]==rule])
        print(rule, nums.mean(axis=0).round(4))
