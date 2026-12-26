"""Check for a shared third word on other sheets away from drawings."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

memory = importlib.import_module("plant-memory")
direction = memory.direction
linger = memory.continuous.replace("w.p.earlierPairs=rule==='Past';",
                                   "w.p.earlierPairs=true; w.p.stay=0.1;")
assert "w.p.stay=0.1;" in linger


def measure(t,w):
    _,_,edges = direction.layouts(t,w)
    after = {x:y for _,x,y in edges}
    triples = [(s,x,y,after[y]) for s,x,y in edges if y in after]
    def score(name,seed,words):
        by = [defaultdict(set) for _ in range(3)]
        for s,x,y,z in triples:
            k = words[x],words[y],words[z]
            for table,key in zip(by,(k[:2],k[1:],k),strict=True):
                table[key].add(s)
        counts = [0,0,0]
        for s,x,y,z in triples:
            k = words[x],words[y],words[z]
            for j,key in enumerate((k[:2],k[1:],k)):
                counts[j] += int(len(by[j][key])>1)
        n = sum(len(v)>1 for v in by[2].values())
        assert counts[2]<=min(counts[:2]) and counts[2]>=2*n
        return [name,seed,len(triples),*counts,n]
    return score


def rows():
    t,w,_ = direction.ends.visitor.context()
    pages,_,_ = direction.layouts(t,w)
    score = measure(t,w)
    yield score("Book",0,w)
    for seed in range(652001,652021):
        rng = random.Random(seed)
        mixed = w.copy()
        for page,_ in pages:
            keys = [k for k in page if k in w]
            bag = [w[k] for k in keys]
            rng.shuffle(bag)
            mixed.update(zip(keys,bag,strict=True))
        yield score("Mixed",seed,mixed)
    def read(raw,blocks,where,words):
        return score(*raw[:2],words)
    for r in direction.rows(read):
        if r[0]=="Fake":
            break
        if r[0].endswith(("Rows","Mixed")):
            yield r
    def trial(job):
        rule,seed = job
        code = memory.continuous if rule=="Past" else linger
        words = direction.ends.warm.generate(dict(t,on=False),seed,rule,w,code)
        return score(rule,seed,words)
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(r,652000+100*j) for j in range(16) for r in ("Past","More")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-third.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed places first last all distinct".split())
        wr.writerows(data)
    print(data[0])
    for name in dict.fromkeys(row[0] for row in data):
        a = np.array([r[3:] for r in data if r[0]==name])
        print(name,a.mean(0).round(5),np.quantile(a[:,-1],[0,.5,1]),sum(a[:,-1]>=data[0][-1]))
