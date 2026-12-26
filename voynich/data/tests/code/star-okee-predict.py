"""Predict each word ending from the other sheets in the same section."""
from collections import Counter,defaultdict
import csv
from math import log2
from random import Random
from statistics import mean

import grid


def samples():
    books = defaultdict(lambda:defaultdict(dict))
    for r in grid.read_tsv(grid.ROOT/"meaning/star-okee-counts.tsv"):
        words = books[r["rule"],int(r["seed"])][r["sheet"]]
        assert r["start"] not in words
        words[r["start"]] = (int(r["dy"]),int(r["y"]))
    assert len(books)==65
    return books


def shuffled(data,rng):
    result = {}
    for s,words in data.items():
        long = sum(v[0] for v in words.values())
        pool = [x for x,v in words.items() for _ in range(sum(v))]
        picked = Counter(rng.sample(pool,long))
        result[s] = {x:(picked[x],sum(v)-picked[x]) for x,v in words.items()}
        assert sum(v[0] for v in result[s].values())==long
    return result


def gains(data,prior=5):
    for sheet,words in data.items():
        train = [v for k,v in data.items() if k!=sheet and k[0]==sheet[0]]
        assert len(train)==3
        d = Counter()
        total = Counter()
        for table in train:
            for x,(a,b) in table.items():
                d[x] += a
                total[x] += a+b
        p = (sum(d.values())+.5)/(sum(total.values())+1)
        for x,(a,b) in words.items():
            pred = (d[x]+p*prior)/(total[x]+prior) if total[x] else p
            change = a*log2(pred/p)+b*log2((1-pred)/(1-p))
            yield sheet,x,a+b,change


def score(data):
    totals = Counter()
    bits = Counter()
    for sheet,_,n,change in gains(data):
        totals[sheet] += n
        bits[sheet] += change
    seq = sorted(data)
    assert seq==["M1","M2","M4","M5","T1","T2","T5","T6"]
    per = [bits[s]/totals[s] for s in seq]
    return [sum(totals.values()),sum(x>0 for x in per),
            *[round(z,9) for z in [sum(bits.values())/sum(totals.values()),mean(per),*per]]]


def rows():
    books = samples()
    rng = Random(757)
    for drop in ("-","okee"):
        for (rule,seed),book in books.items():
            data = {k:{x:v for x,v in table.items() if x!=drop} for k,table in book.items()}
            yield [rule,seed,drop,*score(data)]
            if not seed:
                for i in range(1,1000):
                    yield ["Mixed",i,drop,*score(shuffled(data,rng))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-predict.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed omit words better gain equal m1 m2 m4 m5 t1 t2 t5 t6".split())
        wr.writerows(data)
    print(len(data))
    for omit in ("-","okee"):
        ref = next(r for r in data if r[0]=="Book" and r[2]==omit)
        print(ref)
        for rule in ("Usual","Both","Mixed"):
            use = [r for r in data if r[0]==rule and r[2]==omit]
            print(rule,len(use),[round(mean(r[i] for r in use),6) for i in (4,5,6)],
                  [sum(r[i]>=ref[i] for r in use) for i in (4,5,6)])
