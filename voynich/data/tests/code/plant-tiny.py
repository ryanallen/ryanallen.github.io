"""Give short words a larger weight inside lines of invented plant writing."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

size = importlib.import_module("plant-size")
exact = importlib.import_module("plant-exact")
together = importlib.import_module("first-together")
warm = size.warm
rules = {"Same":{}, "Tiny":{1:2,2:2}, "Four":{4:2}}


def context():
    t,w,s = warm.long.layout()
    t,w,s = warm.subset(t,"Plants",w,s)
    pos,_ = size.places(t,w,s)
    keys = list(w)
    middle = [keys[i] for i in pos["Middle"]]
    pages = [(p[0],p[1]) for p in t["pages"][2:]]

    def lengths(words):
        return Counter(warm.long.unused.shape(words[k])[1] for k in middle)

    book = lengths(w)

    def score(words):
        n = lengths(words)
        gap = sum((book-n).values())
        assert gap==sum((n-book).values())
        pairs = together.counts(words,s)
        top = Counter(words.values()).most_common(10)
        return [n[1]+n[2],sum(n.elements())/len(middle),gap,
                *exact.measure(words,pages),pairs[9],pairs[3],100*sum(x[1] for x in top)/len(words)]

    return t,w,score


def change(t,factors):
    mid = t["lengths"]["mid"].copy()
    for k,v in factors.items():
        mid[str(k)] *= v
    return dict(t,lengths=dict(t["lengths"],mid=mid))


def rows(choices,seeds):
    t,w,score = context()
    yield ["Book",0,*score(w)]
    variants = {r:change(t,f) for r,f in choices.items()}

    def one(pair):
        name,seed = pair
        words = warm.generate(variants[name],seed,name,w,size.node)
        return [name,seed,*score(words)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(one,[(r,i) for i in seeds for r in choices])


def save(data,name,choices,focus):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed tiny mean gap page sheet total pairs once common".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
    print(data[0])
    values = {r:np.array([row[2:] for row in data if row[0]==r]) for r in choices}
    for r,x in values.items():
        print(r,"mean",x.mean(0).round(4))
        print("distance",abs(x-data[0][2:]).mean(0).round(4))
        print(focus,"closer",(abs(values[focus]-data[0][2:])<abs(x-data[0][2:])).sum(0))


if __name__ == "__main__":
    save(list(rows(rules,range(585000,585016))),"plant-tiny",rules,"Tiny")
