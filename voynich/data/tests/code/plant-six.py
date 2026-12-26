"""Enumerate groups of six distinct-word triples from the mixed recipes."""
from collections import Counter,defaultdict
import csv
import importlib
import itertools
import math

import grid

different = importlib.import_module("plant-three-different")
direction = different.direction


def groups(triples):
    n = count = shared = 0
    first = []
    for group in itertools.combinations(triples,6):
        n += 1
        words = set.intersection(*(set(t) for t in group))
        if not words:
            continue
        pairs = Counter(p for t in group for p in (t[:2],t[1:]))
        good = {p for p,k in pairs.items() if k>=4}
        if good:
            count += 1
            shared += any(words.intersection(p) for p in good)
            if not first:
                first = [" ".join(t) for t in group]
    assert n==math.comb(len(triples),6)
    return [len(triples),n,count,shared,*(first or ["-"]*6)]


def rows():
    t,w,_ = direction.ends.visitor.context()
    _,_,edges = direction.layouts(t,w)
    right = {x:y for _,x,y in edges}
    with (grid.ROOT/"meaning/plant-three-different.tsv").open(encoding="utf8") as f:
        old = {(r["source"],int(r["seed"])):int(r["different"]) for r in csv.DictReader(f,delimiter="\t")}
    def score(name,seed,words):
        at = defaultdict(set)
        for s,x,y in edges:
            if y in right:
                at[words[x],words[y],words[right[y]]].add(s)
        triples = sorted(a for a,v in at.items() if len(v)>1 and len(set(a))==3)
        assert len(triples)==old[name,seed]
        return [name,seed,*groups(triples)]
    yield score("Book",0,w)
    def read(raw,blocks,where,words):
        if raw[0]=="ItalianMixed":
            return score(*raw[:2],words)
        return raw[:2]
    for r in direction.rows(read):
        if r[0]=="LatinRows":
            break
        if len(r)>2:
            yield r
    for name,seed,words in different.accents.samples(t,w):
        if name=="ItalianMixed":
            yield score("WholeMixed",seed,words)


if __name__=="__main__":
    data = list(rows())
    assert len(data)==41
    with (grid.ROOT/"meaning/plant-six.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed runs groups both same a b c d e f".split())
        wr.writerows(data)
    for name in ("Book","ItalianMixed","WholeMixed"):
        a = [r for r in data if r[0]==name]
        print(name,[sum(r[j] for r in a) for j in (3,4,5)],sum(r[4]>0 for r in a))
        for r in a:
            if r[4]:
                print(*r)
