"""Does the sign before ee still matter for the next d?"""
from collections import Counter
import csv
import importlib
from math import comb

import grid

sources = importlib.import_module("star-keep-numbers").sources


def measure(lines,drop):
    totals = Counter()
    dist = Counter({0:1})
    variable = 0
    for words in lines:
        places = []
        for w in words:
            i = w.find("ee")
            if i<0 or (drop and w.startswith("qo")):
                continue
            tall = i>0 and w[i-1] in "ktpf"
            d = w[i+2:i+3]=="d"
            places.append((tall,d))
        totals.update(places)
        n = len(places)
        a,b = sum(x for x,y in places),sum(y for x,y in places)
        if not b:
            continue
        ways = {k:comb(a,k)*comb(n-a,b-k) for k in range(max(0,b+a-n),min(b,a)+1)}
        assert sum(ways.values())==comb(n,b)
        variable += len(ways)>1
        new = Counter()
        for i,k in dist.items():
            for j,v in ways.items():
                new[i+j] += k*v
        dist = new
    t = totals[True,True]
    u = totals[False,True]
    n = t+totals[True,False]
    m = u+totals[False,False]
    size = sum(dist.values())
    mean = sum(i*k for i,k in dist.items())
    diff = abs(t*size-mean)
    count = sum(k for i,k in dist.items() if abs(i*size-mean)>=diff)
    return [n,t,round(100*t/n,6),m,u,round(100*u/m,6),variable,round(mean/size,7),round(100*count/size,9)]


def rows():
    for section,source,spaces,lines in sources(str.isalpha):
        for drop in (False,True):
            yield [section,source,spaces,"Omit" if drop else "All",*measure(lines,drop)]


if __name__=="__main__":
    assert measure([["keedy","cheey","oteedy","cheey"]],False)[-1]==round(100/3,9)
    data = list(rows())
    with (grid.ROOT/"meaning/star-before-ee.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section source spaces words tall td rate other od share change mean chance".split())
        wr.writerows(data)
    for r in data:
        if r[2]=="Closed":
            print(*r)
