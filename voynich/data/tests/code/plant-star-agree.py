"""Fix the positions of pairs that were read alike and mix the words within lines."""
from collections import Counter,defaultdict
from statistics import mean
import csv
import importlib
import random
import grid

prior = importlib.import_module("plant-star-copies")


def prepare(data,pages,require):
    pool = []
    ends = []
    for key,ws in data["IT"].items():
        if key.split(".")[0] not in pages:
            continue
        pairs = [(x,y) for x,y in zip(ws,ws[1:])]
        keep = {p for p in pairs if p[0]!=p[1] and all(w.isalpha() for w in p)}
        if require:
            for src in ("ZL","RF"):
                other = data[src].get(key,[])
                keep.intersection_update(zip(other,other[1:]))
        if not keep:
            continue
        positions = [j for j,p in enumerate(pairs) if p in keep]
        ends.extend(w for p in sorted(keep) for w in p)
        can = defaultdict(list)
        for j in sorted(set(positions)|{j+1 for j in positions}):
            if j:
                can[ws[j-1].endswith("y"),ws[j].endswith("y")].append(j)
        pool.append((ws,positions,[g for g in can.values() if len({ws[j] for j in g})>1]))
    return pool,ends


def sample(pool,rng):
    seen = defaultdict(set)
    for i,(ws,positions,groups) in enumerate(pool):
        words = ws.copy()
        if rng:
            for g in groups:
                shuffled = [ws[j] for j in g]
                rng.shuffle(shuffled)
                for j,w in zip(g,shuffled):
                    words[j] = w
        for j in positions:
            if words[j]!=words[j+1]:
                seen[words[j],words[j+1]].add(i)
    return seen


def trial(pools,rng):
    a,b = [sample(pool,rng) for pool in pools]
    shared = a.keys() & b.keys()
    return [len(shared),*[len({i for p in shared for i in d[p]}) for d in (a,b)]]


def rows():
    data,groups = prior.readings()
    counts = Counter(w for ws in data["IT"].values() for w in ws)
    for kind,require in (("All",False),("Agree",True)):
        pools,ends = zip(*(prepare(data,ps,require) for ps in groups))
        rng = random.Random(852)
        actual = trial(pools,None)
        assert actual[0]==(38 if require else 71)
        draws = list(zip(*(trial(pools,rng) for _ in range(499))))
        for k,(pool,words) in enumerate(zip(pools,ends),1):
            yield [kind,("Plants","Stars")[k-1],len(pool),sum(bool(g) for _,_,g in pool),
                   round(mean(map(len,words)),4),round(mean(counts[w] for w in words),4),
                   *[x for j in (0,k) for x in (actual[j],round(mean(draws[j]),4),
                                                 sum(v>=actual[j] for v in draws[j]))]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-agree.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("group section lines movable size uses pairs expected high hit base reached".split())
        wr.writerows(data)
    for r in data:
        print(*r)
