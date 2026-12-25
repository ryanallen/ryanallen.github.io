"""Exact chance of noticing one chosen pair at real line breaks.

    python tools/joins-chance.py sources/corpora
"""
import csv
import importlib
from math import comb
import numpy as np
import grid

hands=importlib.import_module("joins-hands")


def distribution(joins,key):
    x,y=key
    n=len(joins)
    a=sum(i==x for i,j in joins)
    b=sum(j==y for i,j in joins)
    weights=[comb(a,k)*comb(n-a,b-k) for k in range(min(a,b)+1)]
    assert sum(weights)==comb(n,b)
    return np.array([w/sum(weights) for w in weights])


def test(pages,key,sign):
    normal=np.ones(1)
    real=0
    for page in pages:
        breaks=hands.links(page,True)
        real+=breaks.count(key)
        normal=np.convolve(normal,distribution(breaks,key))
    counts=np.arange(len(normal))
    # One pair at a time, with a fourfold change in odds and fixed margins.
    planted=normal*4.**(sign*counts)
    planted/=sum(planted)
    tail=normal.cumsum() if sign<0 else normal[::-1].cumsum()[::-1]
    possible=counts[normal>0]
    assert np.isclose(normal.sum(),1) and normal[real]>0
    return [real,round(counts@normal,3),possible.min(),possible.max(),
            round(100*tail[real],3),round(100*sum(planted[tail<=.05+1e-12]),3)]


def main():
    assert np.allclose(distribution(["aa","ab","ba","bb"],("a","b")),[1/6,4/6,1/6])
    it=hands.groups()
    _,one,two=next(it)
    rules=[hands.choose(p) for p in [one,two]]
    rows=[]
    for key in sorted(rules[0].keys()&rules[1].keys()):
        if rules[0][key]!=rules[1][key]:
            continue
        sign=rules[0][key]
        for h,pages in enumerate([one,two],1):
            rows.append(["".join(key),h,"More" if sign>0 else "Fewer",*test(pages,key,sign)])
    print(*rows,sep="\n")
    print("Tests",len(rows),"no power",sum(not r[-1] for r in rows))
    with (grid.ROOT/"meaning/joins-chance.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pair hand direction seen expected low high chance power".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
