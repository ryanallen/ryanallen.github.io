"""Choose how often a beginning must occur before it helps predict endings."""
from collections import Counter
import csv
import importlib
from math import log2
from random import Random

import grid

old = importlib.import_module("star-okee-predict")
weights = (1,5,20,80)
minimum = (1,5,10,20,40)


def test(data):
    gain = {(n,k):0.0 for n in minimum for k in weights}
    used = Counter()
    words = 0
    for sheet,table in data.items():
        d,total = Counter(),Counter()
        for key,source in data.items():
            if key==sheet or key[0]!=sheet[0]:
                continue
            for x,(a,b) in source.items():
                d[x] += a
                total[x] += a+b
        p = (sum(d.values())+.5)/(sum(total.values())+1)
        for x,(a,b) in table.items():
            words += a+b
            if not total[x]:
                continue
            for k in weights:
                q = (d[x]+k*p)/(total[x]+k)
                change = a*log2(q/p)+b*log2((1-q)/(1-p))
                for n in minimum:
                    if total[x]<n:
                        break
                    gain[n,k] += change
                    if k==weights[0]:
                        used[n] += a+b
    return [(n,k,used[n],words,round(g/words,9)) for (n,k),g in gain.items()]+[(0,0,0,words,0.)]


def rows():
    check = {(r["rule"],int(r["seed"]),r["omit"]):float(r["gain"])
             for r in grid.read_tsv(grid.ROOT/"meaning/star-okee-predict.tsv")}
    rng = Random(757)
    def one(rule,seed,drop,data):
        tests = test(data)
        assert abs(tests[1][-1]-check[rule,seed,drop])<1.1e-9
        best = max(tests,key=lambda t:t[-1])
        for t in tests:
            if t==best or rule=="Book":
                yield [rule,seed,drop,int(t==best),*t]
    for drop in ("-","okee"):
        for (rule,seed),book in old.samples().items():
            data = {k:{x:v for x,v in table.items() if x!=drop} for k,table in book.items()}
            yield from one(rule,seed,drop,data)
            if not seed:
                for i in range(1,1000):
                    yield from one("Mixed",i,drop,old.shuffled(data,rng))


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-minimum.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed omit best minimum weight used total gain".split())
        wr.writerows(data)
    print(len(data))
    for omit in ("-","okee"):
        ref = next(r for r in data if r[0]=="Book" and r[2]==omit and r[3])
        print(ref)
        for rule in ("Usual","Both","Mixed"):
            use = [r for r in data if r[0]==rule and r[2]==omit]
            print(rule,len(use),sum(r[-1]>=ref[-1] for r in use))
        print([r[4:] for r in data if r[0]=="Book" and r[2]==omit and r[-1]>0])
