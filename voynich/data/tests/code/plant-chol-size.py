"""Test an exact word and a substring on sheets with large leaves."""
from collections import defaultdict
import csv
import importlib
from itertools import product
from random import Random
import re

import grid

edge = importlib.import_module("plant-edge-guess")


def sample():
    t,w,names,plants = edge.layout()
    g,labels = edge.groups(names,plants)
    lines = {l:p[0] for p,ls in zip(t["pages"],t["lines"],strict=True) if p[0] in labels for _,_,_,_,l in ls}
    raw = edge.words(w,labels)
    for source,space,text in edge.made.sites.readings.copies(set(lines)):
        if space!="Closed":
            continue
        pages = {p:[] for p in labels}
        for l,p in lines.items():
            pages[p].extend(x for x in text.get(l,[]) if x.isalpha())
        if source=="ZL":
            assert pages==raw
        assert all(pages.values())
        yield source,pages,names,plants,g


def marks(pages,plants,narrow):
    pat = r"\b(?:very large|huge|giant)\b" if narrow else r"\b(?:large|huge|giant)\b"
    return [p for p in pages if re.search(pat,plants[p][0][2])]


def score(pages,names,g,marked,match,narrow,rng):
    totals = {p:len(v) for p,v in pages.items()}
    counts = {p:sum((w=="chol") if match=="Exact" else ("chol" in w) for w in v) for p,v in pages.items()}
    k,n = sum(counts.values()),sum(totals.values())
    assert len({names[p] for p in marked})==len(marked)
    def delta(items,skip=None):
        a,b = sum(counts[p] for p in items),sum(totals[p] for p in items)
        c,d = k-a,n-b
        if skip is not None:
            c -= sum(counts[p] for p in g[skip])
            d -= sum(totals[p] for p in g[skip])
        return 100*(a/b-c/d)
    gap = delta(marked)
    small,big = sorted(delta([q for q in marked if q!=p],names[p]) for p in marked)[::len(marked)-1]
    options = []
    for p in marked:
        group = sorted(g[names[p]],key=lambda q:(totals[q],q))
        if narrow:
            at = group.index(p)//2*2
            group = group[at:at+2]
        options.append(group)
    draws = [delta(choice) for choice in product(*options)]
    tail = sum(v>=gap for v in draws)
    two = sum(abs(v)>=abs(gap) for v in draws)
    mixed = sum(rng.choice(draws)>=gap for _ in range(4999))
    a,b = sum(counts[p] for p in marked),sum(totals[p] for p in marked)
    return [len(marked),a,b,k-a,n-b,round(gap,7),len(draws),tail,two,mixed,round(small,7),round(big,7)]


def rows():
    rng = Random(770)
    for source,pages,names,plants,g in sample():
        for narrow in (False,True):
            marked = marks(pages,plants,narrow)
            assert len(marked)==(5 if narrow else 8)
            for match in ("Exact","Contains"):
                for near in (False,True):
                    yield [source,"Very large" if narrow else "Large",match,"Pairs" if near else "Sheet",
                           *score(pages,names,g,marked,match,near,rng)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-chol-size.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source size match scope pages hits words elsewhere others gap ways tail either mixed low high".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[2]=="Exact" or r[0]=="ZL":
            print(*r)
