"""Freeze one section's pairs and look for them on lines of the other."""
from collections import Counter
from statistics import mean
import csv
import random
import importlib
import grid
import texts_all

agree = importlib.import_module("plant-star-agree")


def poolset():
    data,groups = agree.prior.readings()
    sheets = {r["page"]:r["sheet"] for r in texts_all.R}
    at = {id(ws):sheets[key.split(".")[0]] for key,ws in data["IT"].items()}
    pools = [agree.prepare(data,ps,True)[0] for ps in groups]
    return pools,[[at[id(ws)] for ws,_,_ in pool] for pool in pools]


def lines(pairs,target):
    return {i for p in pairs & target.keys() for i in target[p]}


def rows():
    pools,sheets = poolset()
    for s,source in enumerate(("Plants","Stars")):
        book = agree.sample(pools[s],None)
        target = pools[1-s]
        goals = [set(book),{p for p,v in book.items() if len({sheets[s][i] for i in v})>=2}]
        rng = random.Random(854)
        actual = agree.sample(target,None)
        results = [[],[]]
        for _ in range(999):
            sample = agree.sample(target,rng)
            for v,pairs in zip(results,goals):
                v.append(lines(pairs,sample))
        for need,pairs,draws in zip((1,2),goals,results):
            hits = lines(pairs,actual)
            counts = Counter(i for d in draws for i in d)
            fixed = sum(counts[i]==len(draws) for i in hits)
            variable = sum(0<counts[i]<len(draws) for i in hits)
            never = len(hits)-fixed-variable
            yield [source,need,len(pairs),len(target),len(hits),fixed,variable,never,
                   round(mean(map(len,draws)),4),sum(len(d)>=len(hits) for d in draws)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-way.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source need candidates lines hits fixed variable never base high".split())
        wr.writerows(data)
    for r in data:
        print(*r)
