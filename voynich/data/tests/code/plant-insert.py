"""Can a word with a plant book's distribution be found in a made-up book?"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from math import comb

import grid
import numpy as np

wide = importlib.import_module("plant-wide")
four = wide.four
other = four.other
variants = ["Untouched","One","Two","Four","Scatter"]


def score(rows,rng):
    n = len(rows)
    counts = np.bincount(rows.ravel())
    expected = np.array([n*(1-comb(40*n-int(v),40)/comb(40*n,40)) for v in counts])
    actual = np.array([len(set(np.flatnonzero(rows.ravel()==i)//40)) for i in range(len(counts))])
    win = np.argmax(actual-expected)
    gap = actual[win]-expected[win]
    columns = np.tile(np.repeat(np.arange(n),40),(199,1))
    locations = rng.permuted(columns,axis=1)
    exceed = np.zeros(len(locations),dtype=bool)
    start = 0
    for m,avg in zip(counts,expected):
        if m and min(n,m)-avg >= gap-1e-10:
            subset = np.sort(locations[:,start:start+m],axis=1)
            hit = 1+np.count_nonzero(np.diff(subset,axis=1),axis=1)
            exceed |= hit-avg >= gap-1e-10
        start += m
    assert start==40*n
    return int(win<4),int(exceed.sum()<10)


def trials(book,seed,case,amounts):
    n = len(amounts)
    ids = {}
    base = np.array([[ids.setdefault(w,len(ids)+4) for w in c[:40]] for c in book[:n]],dtype=np.int32)
    rng = np.random.default_rng([576,seed,n])
    results = defaultdict(list)
    for trial in range(5):
        positions = np.concatenate([40*i+rng.choice(40,v,replace=False) for i,v in enumerate(rng.permutation(amounts))])
        assert len(set(positions)) == sum(amounts)
        for rule in variants:
            data = base.copy()
            if rule=="Scatter":
                data.ravel()[rng.choice(data.size,sum(amounts),replace=False)] = 0
            elif rule!="Untouched":
                data.ravel()[positions] = rng.integers({"One":1,"Two":2,"Four":4}[rule],size=len(positions))
                assert sorted(np.sum(data<4,axis=1))==sorted(amounts)
            chosen,high = score(data,rng)
            results[rule].append([chosen,high,chosen*high])
    for rule,v in results.items():
        yield [case,rule,seed,len(v),*np.sum(v,axis=0)]


def rows():
    (_,latin),(_,german) = list(four.endings.herbals())
    counts = {"Latin":[c[:40].count("accipe") for c in latin if len(c)>=40][:76],
              "German":[c[:40].count("latine") for c in german if len(c)>=40]}
    assert [(sum(v),len(v)-v.count(0)) for v in counts.values()] == [(85,66),(25,25)]
    t,w,s = other.long.layout()
    t,w,_ = other.warm.subset(t,"Plants",w,s)

    def trial(seed):
        words = other.warm.generate(t,seed,"Sheet",w,four.both.node)
        by = defaultdict(list)
        for (p,l,i),word in words.items():
            by[p].append(word)
        book = [by[p[0]] for p in t["pages"][2:]]
        return [r for case,amounts in counts.items() for r in trials(book,seed,case,amounts)]
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,range(567000,567012)):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-insert.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("case rule seed trials chosen high both".split())
        wr.writerows(data)
    for case in ("Latin","German"):
        for rule in variants:
            print(case,rule,np.sum([r[3:] for r in data if r[:2]==[case,rule]],axis=0))
