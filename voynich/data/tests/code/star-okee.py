"""Rank intact sheets by how often the same beginning takes dy."""
import csv
from fractions import Fraction
import importlib
from itertools import combinations

import grid

prior = importlib.import_module("star-bath-stems")


def counts(pages,sheets):
    return {name:prior.choices({p:v for p,v in pages.items() if sheets.get(p)==name},None,sheets)
            for name in sorted(set(sheets.values()))}


def eligible(data):
    return sorted(x for x in set.intersection(*(set(v) for v in data.values()))
                  if all(any(v[x][k] for v in data.values()) for k in (0,1)))


def wins(data,x,group):
    rate = {s:Fraction(v[x][0],sum(v[x])) for s,v in data.items()}
    return sum((rate[a]>rate[b])+.5*(rate[a]==rate[b]) for a in group for b in rate.keys()-group)


def rows():
    t,_,_ = prior.once.sites.other.around.warm.long.layout()
    sheets = {p[0]:p[1] for p in t["pages"] if p[2]=="B" and p[4] in ("biological","stars")}
    left = frozenset(p[1] for p in t["pages"] if p[4]=="biological" and p[2]=="B")
    samples = {(label,source,space):pages for label,source,space,mode,pages in prior.once.samples() if mode=="Plain"}
    for label,source,space in samples:
        if label!="Baths":
            continue
        data = counts(samples[label,source,space]|samples["Stars",source,space],sheets)
        assert len(data)==8 and len(left)==4
        keys = eligible(data)
        results = {frozenset(g):{x:wins(data,x,frozenset(g)) for x in keys} for g in combinations(data,4)}
        assert len(results)==70
        for x in sorted(set(keys)|{"okee"}):
            raw = [v.get(x,(0,0)) for v in data.values()]
            if x in keys:
                observed = results[left][x]
                gap = abs(observed-8)
                one = sum(abs(r[x]-8)>=gap for r in results.values())
                best = sum(max(abs(y-8) for y in r.values())>=gap for r in results.values())
                assert 2<=one<=best<=70
            else:
                observed = one = best = -1
            for sheet,(dy,y) in zip(data,raw,strict=True):
                yield [source,space,x,sheet,dy,y,len(keys),observed,one,best]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces start sheet dy y choices wins one any".split())
        wr.writerows(data)
    print(len(data))
    for row in data:
        if row[3]=="M1":
            print(*row[:3],*row[6:])
        if row[:3]==["ZL","Closed","okee"]:
            print(*row[3:6])
