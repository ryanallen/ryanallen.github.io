"""Require three different words in the runs used to check concentration."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid

accents = importlib.import_module("plant-accents")
freq = accents.freq
direction = freq.direction


def measure(t,w):
    _,_,edges = direction.layouts(t,w)
    right = {x:y for _,x,y in edges}
    def score(name,seed,words):
        by = defaultdict(set)
        for s,x,y in edges:
            if y in right:
                by[words[x],words[y],words[right[y]]].add(s)
        allruns = sorted(a for a,v in by.items() if len(v)>1)
        triples = [a for a in allruns if len(set(a))==3]
        n = len(triples)
        word,pair = freq.shared.common(triples)
        draws = 200 if n>=6 else 0
        rng = random.Random(seed+655)
        both = sum(a==6 and b>=4 for a,b in
                   (freq.shared.common(rng.sample(triples,6)) for _ in range(draws)))
        return [name,seed,len(allruns),n,word,pair,draws,both]
    return score


def rows():
    t,w,_ = direction.ends.visitor.context()
    score = measure(t,w)
    yield score("Book",0,w)
    def read(raw,blocks,where,words):
        if raw[0] in ("ItalianRows","ItalianMixed"):
            return score(*raw[:2],words)
        return raw[:2]
    for r in direction.rows(read):
        if r[0]=="LatinRows":
            break
        if len(r)>2:
            yield r
    for name,seed,words in accents.samples(t,w):
        yield score(name.replace("Italian","Whole"),seed,words)
    def trial(seed):
        words = direction.ends.warm.generate(dict(t,on=False),seed,"More",w,freq.third.linger)
        return score("More",seed,words)
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[652000+100*j for j in range(16)])


if __name__=="__main__":
    data = list(rows())
    assert data[0][2:]==[6,6,6,4,200,200]
    for name in dict.fromkeys(r[0] for r in data):
        a = [r for r in data if r[0]==name]
        print(name,len(a),sum(r[3] for r in a),sum(r[6]>0 for r in a),
              sum(r[6] for r in a),sum(r[7] for r in a),sum(r[7]>0 for r in a))
    with (grid.ROOT/"meaning/plant-three-different.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed runs different word pair draws both".split())
        wr.writerows(data)
