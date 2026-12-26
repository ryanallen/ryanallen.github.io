"""Switch tails at shared interior words without changing pairs on any sheet."""
from collections import Counter,defaultdict
import csv
import importlib
import random

import grid
import numpy as np

shared = importlib.import_module("plant-common")
third = shared.third
direction = third.direction


def setup(t,w,words):
    _,_,edges = direction.layouts(t,w)
    right = {x:y for _,x,y in edges}
    has_left = set(right.values())
    groups = defaultdict(list)
    original = []
    sheets = []
    for sheet,x,y in edges:
        if x in has_left:
            continue
        line = [x]
        while line[-1] in right:
            line.append(right[line[-1]])
        for k in line[1:-1]:
            groups[sheet,words[k]].append(k)
        original.append(line)
        sheets.append(sheet)
    bins = [a for a in groups.values() if len(a)>1]
    def count(lines):
        pairs = Counter()
        triples = Counter()
        singles = Counter()
        for s,line in zip(sheets,lines,strict=True):
            u = [words[k] for k in line]
            singles.update((s,a) for a in u)
            pairs.update(zip([s]*len(u),u,u[1:]))
            triples.update((s,a) for a in zip(u,u[1:],u[2:]))
        return singles,pairs,triples
    base,pair,ref = count(original)
    assert sum(pair.values())==len(edges) and sum(ref.values())==3346
    def score(seed):
        rng = random.Random(seed)
        lines = list(original)
        address = {k:i for i,line in enumerate(lines) for k in line}
        for _ in range(4 if seed else 0):
            order = bins[:]
            rng.shuffle(order)
            for group in order:
                a = group[:]
                rng.shuffle(a)
                for x,y in zip(a[::2],a[1::2]):
                    i,j = address[x],address[y]
                    if i==j:
                        continue
                    p,q = lines[i],lines[j]
                    c,d = p.index(x)+1,q.index(y)+1
                    assert c<len(p) and d<len(q) and sheets[i]==sheets[j]
                    for k in p[c:]:
                        address[k] = j
                    for k in q[d:]:
                        address[k] = i
                    lines[i],lines[j] = p[:c]+q[d:],q[:d]+p[c:]
        singles,pairs,triples = count(lines)
        assert base==singles and pair==pairs and sum(triples.values())==3346
        changed = sum((ref-triples).values())
        at = Counter(t for s,t in triples)
        repeated = [t for t,n in at.items() if n>=2]
        a,b = shared.common(repeated)
        return [seed,changed,len(repeated),a,b,int(a>=6 and b>=4)]
    return score


def rows():
    t,w,_ = direction.ends.visitor.context()
    for name,seed,code in [("Book",0,None),("Past",652000,third.memory.continuous),("More",652000,third.linger)]:
        words = direction.ends.warm.generate(dict(t,on=False),seed,name,w,code) if seed else w
        score = setup(t,w,words)
        for n in [0,*range(656001,656200)]:
            yield [name,seed,*score(n)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-tails.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed shuffle changed runs word pair both".split())
        wr.writerows(data)
    for j in range(0,len(data),200):
        a = np.array([r[3:] for r in data[j+1:j+200]])
        print(data[j],a.mean(0).round(4),np.sum(a[:,1:] >= [6,6,4,1],axis=0))
