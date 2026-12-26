"""Count how often one word or pair occurs in a set of repeated triples."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

third = importlib.import_module("plant-third")
direction = third.direction


def common(triples):
    word = Counter()
    pair = Counter()
    for t in triples:
        word.update(set(t))
        pair.update({t[:2],t[1:]})
    return max(word.values(),default=0),max(pair.values(),default=0)


def rows():
    t,w,_ = direction.ends.visitor.context()
    _,_,edges = direction.layouts(t,w)
    right = {x:y for _,x,y in edges}
    with (grid.ROOT/"meaning/plant-third.tsv").open(encoding="utf8") as f:
        check = {(r["source"],int(r["seed"])):int(r["distinct"]) for r in csv.DictReader(f,delimiter="\t")}
    def score(name,seed,words):
        at = defaultdict(set)
        for s,x,y in edges:
            if y in right:
                at[words[x],words[y],words[right[y]]].add(s)
        triples = sorted(k for k,v in at.items() if len(v)>1)
        n = len(triples)
        if seed<655000:
            assert check[name,seed]==n
        a,b = common(triples)
        rng = random.Random(seed+655)
        draws = 200 if n>=6 else 0
        word = pair = both = 0
        for _ in range(draws):
            i,j = common(rng.sample(triples,6))
            word += i==6
            pair += j>=4
            both += i==6 and j>=4
        return [name,seed,n,a,b,n-a,draws,word,pair,both]
    yield score("Book",0,w)
    def read(raw,blocks,where,words):
        if raw[0].endswith(("Rows","Mixed")):
            return score(*raw[:2],words)
        return raw[:2]
    for r in direction.rows(read):
        if r[0]=="Fake":
            break
        if len(r)>2:
            yield r
    def trial(seed):
        words = direction.ends.warm.generate(dict(t,on=False),seed,"More",w,third.linger)
        return score("More",seed,words)
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[652000+100*j for j in range(16)]+[655000+100*j for j in range(48)])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-common.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed runs word pair left draws all four both".split())
        wr.writerows(data)
    print(data[0])
    for name in dict.fromkeys(row[0] for row in data):
        a = np.array([r[2:] for r in data if r[0]==name])
        print(name,len(a),sum(a[:,0]>=6),a[:,:4].mean(0).round(4),a[:,4:].sum(0),
              (a[:,5:]>0).sum(0),sum((a[:,0]>=6)&(a[:,3]==0)))
