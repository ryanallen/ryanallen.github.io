"""Equalize plant page lengths, then compare ranks and repeated uses."""
from collections import Counter,defaultdict
import csv
from functools import lru_cache
import importlib
from math import comb
from random import Random
from statistics import mean,median
import grid

prior = importlib.import_module("plant-word-counts")
edge = prior.edge
bands = [(1,1),(2,5),(6,12),(13,20),(21,35)]


@lru_cache(None)
def seen(n,amount,k):
    return 1-comb(n-amount,k)/comb(n,k)


def books():
    for src,pages,*_ in prior.test.size.sample():
        yield (src,0),pages
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    for seed in range(780000,782400,100):
        yield ("Fake",seed),edge.words(edge.warm.generate(t,seed,"Usual",w,edge.made.code),labels)


def sample(pages,sizes,rng):
    parts = defaultdict(list)
    for p,n in sizes.items():
        for w,m in Counter(rng.sample(pages[p],n)).items():
            parts[w].append(m)
    return [parts[w] for w in sorted(parts,key=lambda w:(-sum(parts[w]),w))[:35]]


def scores(data,rounds=32):
    sizes = {p:min(len(d[p]) for d in data.values()) for p in next(iter(data.values()))}
    n = sum(sizes.values())
    rng = Random(781)
    @lru_cache(None)
    def expected(k):
        return sum(seen(n,m,k) for m in sizes.values())
    totals = defaultdict(list)
    for _ in range(rounds):
        drawn = {b:sample(pages,sizes,rng) for b,pages in data.items()}
        k = min(sum(ws[11]) for ws in drawn.values())
        for key,ws in drawn.items():
            assert sum(ws[-1])<50
            common = sum(sum(v)>=50 for v in ws)
            reach = mean(sum(seen(sum(v),m,k) for m in v) for v in ws[:12])
            for a,b in bands:
                subset = ws[a-1:b]
                uses = sum(sum(v) for v in subset)
                pages = sum(map(len,subset))
                baseline = sum(expected(sum(v)) for v in subset)
                totals[key,a,b].append([common,uses,100*uses/n,100*(uses-pages)/uses,
                                        100*(baseline-pages)/uses,k,reach,expected(k)])
    for (key,a,b),values in totals.items():
        yield [*key,a,b,n,*[round(mean(col),6) for col in zip(*values)]]


if __name__=="__main__":
    data = list(scores(dict(books())))
    with (grid.ROOT/"meaning/plant-word-ranks.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial first last length common uses share repeats extra cap pages baseline".split())
        wr.writerows(data)
    for a,b in bands:
        real = [r for r in data if r[2]==a and r[0]!="Fake"]
        fake = [r for r in data if r[2]==a and r[0]=="Fake"]
        print(a,b,real[0][4])
        for i in ([5,10,11,12,7,9] if a==1 else [7,9]):
            v = [r[i] for r in fake]
            print(i,*(round(r[i],3) for r in real),"vs",*[round(f(v),3) for f in (min,median,max)])
