"""Align the top ten exact doubles on named working lines and check every mismatch."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import groupby
import random
import re

import grid

before = importlib.import_module("star-preceding")


def doubles(words,top,numbered):
    def clear(u):
        return bool(re.fullmatch(r"(?:[a-z]|@[0-9]{3})+",u)) if numbered else u.isalpha()
    out = Counter()
    for yes,g in groupby(words,key=clear):
        a = list(g)
        if yes and len(a)>=3:
            out.update(u for u,v in zip(a,a[1:]) if u==v and u in top)
    return out


def rows():
    base = grid.read_tsv(grid.ROOT/"meaning/star-neal.tsv")
    top = {r["word"] for r in base if (r["section"],r["source"],r["spaces"])==("Stars","ZL","Closed") and int(r["rank"])}
    assert len(top)==10
    lines = {key:d for key,space,d in before.full() if space=="Closed"}
    original = lines["ZL"]
    groups = defaultdict(list)
    for l in sorted(original):
        groups[l.split(".")[0]].append(l)
    ref = {l:doubles(words,top,False) for l,words in original.items()}
    assert sum(sum(c.values()) for c in ref.values())==32
    for key in ("IT","RF"):
        other = {l:doubles(words,top,True) for l,words in lines[key].items()}
        assert set(ref)==set(other)
        n = sum(sum(c.values()) for c in other.values())
        if key=="RF":
            assert n==22
        def shared(mapping):
            return sum(sum((ref[l]&other[mapping[l]]).values()) for l in ref if ref[l])
        hit = shared({l:l for l in ref})
        rng = random.Random(717000)
        high = 0
        for _ in range(999):
            mapping = {}
            for names in groups.values():
                mapping.update(zip(names,rng.sample(names,len(names))))
            high += shared(mapping)>=hit
        print(key,n,hit,32-hit,n-hit,high)
        for line in sorted(original):
            for w in sorted(set(ref[line])|set(other[line])):
                x,y = ref[line][w],other[line][w]
                if x!=y:
                    print(key,line,w,x,y," ".join(lines[key][line]))
                yield [key,line,w,x,y,n,hit,32-hit,n-hit,high," ".join(original[line])," ".join(lines[key][line])]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-lost-pairs.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source line word original other count common lost gained hits first second".split())
        wr.writerows(data)
    print(len(data))
