"""Compare matches elsewhere on nearby and distant selected plant pages."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import itertools

import grid
import numpy as np

memory = importlib.import_module("plant-memory")
mixed = memory.mixed


def measure(t,w):
    _,_,edges = memory.direction.layouts(t,w)
    order = {p[0]:i for i,p in enumerate(t["pages"][2:])}
    chosen = {k[:2] for k in mixed.layout(t,w)}
    parts = defaultdict(list)
    for s,x,y in edges:
        if x[:2] in chosen:
            parts[x[:2]].append((x,y))
    blocks = []
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        lines = [(p[0],r[-1]) for r in ls if (p[0],r[-1]) in chosen]
        for a,b in zip(lines[::2],lines[1::2],strict=True):
            blocks.append((p[1],order[p[0]],[x+y for x,y in itertools.product(parts[a],parts[b])]))
    assert len(blocks)==284
    def score(rule,seed,words):
        signs = {u:mixed.signs(u) for u in set(words.values())}
        at = defaultdict(set)
        for s,x,y in edges:
            at[words[x],words[y]].add((s,order[x[0]]))
        totals = []
        n = 0
        for s,page,choices in blocks:
            def where(a,b):
                distances = [abs(q-page) for sheet,q in at.get((a,b),()) if sheet!=s]
                return np.array([bool(distances),any(d<=8 for d in distances),
                                 any(d>8 for d in distances)],dtype=int)
            hits = []
            for x,y,z,r in choices:
                a,b,c,d = words[x],words[y],words[z],words[r]
                if len({a,b,c,d})!=4:
                    continue
                if ((len(signs[a])>=2 and signs[a][-2:]==signs[c][-2:]) or
                    (len(signs[b])>=2 and signs[b][:2]==signs[d][:2])):
                    hits.append([where(a,b)+where(c,d),where(a,d)+where(c,b)])
            if hits:
                totals.append(np.mean(hits,axis=0))
                n += len(hits)
        before,after = 50*np.mean(totals,axis=0)
        return [[rule,seed,name,len(totals),n,round(a,6),round(b,6),round(a-b,6)]
                for name,a,b in zip(("All","Near","Far"),before,after,strict=True)]
    return score


def rows():
    t,w,_ = memory.direction.ends.visitor.context()
    score = measure(t,w)
    with (grid.ROOT/"meaning/plant-memory.tsv").open(encoding="utf8") as f:
        old = {(r["rule"],int(r["seed"])):float(r["gain"]) for r in csv.DictReader(f,delimiter="\t")}
    def trial(job):
        rule,seed = job
        words = memory.direction.ends.warm.generate(dict(t,on=False),seed,rule,w,memory.continuous) if seed else w
        result = score(rule,seed,words)
        if seed<651000:
            assert result[0][-1]==old[rule,seed]
        return result
    yield from trial(("Book",0))
    jobs = [(r,648000+100*j) for j in range(16) for r in ("Forget","Keep","Past")]
    jobs.extend(("Past",651000+100*j) for j in range(16))
    with ThreadPoolExecutor(3) as pool:
        for group in pool.map(trial,jobs):
            yield from group


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-distance.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed range blocks choices before after gain".split())
        wr.writerows(data)
    for row in data[:3]:
        print(row)
        for rule in ("Forget","Keep","Past"):
            a = np.array([r[5:] for r in data if r[0]==rule and r[2]==row[2]])
            print(rule,a.mean(0).round(5),np.quantile(a[:,-1],[0,.5,1]),sum(a[:,-1]>=row[-1]))
