"""Remove triples containing the most frequent word without joining across it."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

shared = importlib.import_module("plant-common")
third = shared.third
direction = shared.direction


def measure(t,w):
    _,_,edges = direction.layouts(t,w)
    right = {x:y for _,x,y in edges}
    def score(name,seed,words):
        at = defaultdict(set)
        for s,x,y in edges:
            if y in right:
                at[words[x],words[y],words[right[y]]].add(s)
        triples = sorted(k for k,v in at.items() if len(v)>1)
        freq = Counter(words[k] for k in w)
        top = min(freq,key=lambda k:(-freq[k],k))
        def leader(counter):
            if not counter:
                return "-",0
            k = min(counter,key=lambda u:(-counter[u],u))
            return k,counter[k]
        word,n = leader(Counter(u for a in triples for u in set(a)))
        pair,m = leader(Counter(u for a in triples for u in {a[:2],a[1:]}))
        rest = [a for a in triples if top not in a]
        def test(ls):
            if len(ls)<6:
                return 0,0
            rng = random.Random(seed+655)
            return 200,sum(a==6 and b>=4 for a,b in (shared.common(rng.sample(ls,6)) for _ in range(200)))
        return [name,seed,top,freq[top],len(triples),word,n," ".join(pair),m,
                *test(triples),len(rest),*test(rest)]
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
    def trial(seed):
        words = direction.ends.warm.generate(dict(t,on=False),seed,"More",w,third.linger)
        return score("More",seed,words)
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[652000+100*j for j in range(16)])


def report(data):
    print(data[0])
    for name in dict.fromkeys(row[0] for row in data):
        group = [r for r in data if r[0]==name]
        print(name,Counter(r[2] for r in group),Counter(r[5] for r in group).most_common(3),
              Counter(r[7] for r in group).most_common(3),np.sum([r[9:] for r in group],axis=0),
              sum(r[11]>=6 for r in group))


header = "source seed top count runs word most pair used draws both left tries again".split()


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-common.tsv").open(encoding="utf8") as f:
        old = {(r["source"],int(r["seed"])):[int(r[k]) for k in ("runs","word","pair","draws","both")]
               for r in csv.DictReader(f,delimiter="\t")}
    for r in data:
        assert old[r[0],r[1]]==[r[4],r[6],r[8],r[9],r[10]]
    with (grid.ROOT/"meaning/plant-frequent.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow(header)
        wr.writerows(data)
    report(data)
