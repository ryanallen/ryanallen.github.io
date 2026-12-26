"""Exact outcomes for placing two spellings back within each clear stretch."""
from collections import Counter
import csv
import importlib
from itertools import combinations,groupby
from math import comb,prod

import grid

test = importlib.import_module("star-interchange")
a,b = test.a,test.b


def score(lines):
    aa,bb,pure = 0,0,0
    for r in lines:
        aa += sum(x==y==a for x,y in zip(r,r[1:]))
        bb += sum(x==y==b for x,y in zip(r,r[1:]))
        pure += len(r)>1 and len(set(r))==1
    return aa,bb,pure


def outcomes(parts):
    pool = [w for r in parts for w in r]
    n = len(pool)
    out = Counter()
    for place in combinations(range(n),pool.count(a)):
        line = [b]*n
        for i in place:
            line[i] = a
        rows = []
        start = 0
        for part in parts:
            rows.append(line[start:start+len(part)])
            start += len(part)
        out[score(rows)] += 1
    assert sum(out.values())==comb(n,pool.count(a))
    return out


def measure(pages,sheets):
    totals = Counter({(0,0,0):1})
    other = Counter()
    factors,original,change = [],[],[]
    for page in sorted(sheets):
        for line,start,words in pages[page]:
            other.update(x for x,y in zip(words,words[1:]) if x==y and x not in (a,b))
            parts = [list(g) for keep,g in groupby(words,key=lambda w:w in (a,b)) if keep]
            if not any(len(r)>1 for r in parts):
                continue
            original.extend(parts)
            result = outcomes(parts)
            factors.append(sum(result.values()))
            if len({c for x,y,c in result})>1:
                change.append(line+"/"+str(start))
            updated = Counter()
            for (x,y,z),n in totals.items():
                for (h,i,j),m in result.items():
                    updated[x+h,y+i,z+j] += n*m
            totals = updated
    assert prod(factors)==sum(totals.values())
    aa,bb,pure = score(original)
    cutoff = max(other.values())
    for label,minimum in [("All",0),("Leaders",cutoff)]:
        eligible = int(min(aa,bb)>=minimum)
        counts = Counter({k:v for k,v in totals.items() if min(k[:2])>=minimum})
        n = sum(counts.values())
        hits = [sum(m for (x,y,z),m in counts.items() if predicate(x,y,z)) for predicate in
                (lambda x,y,z:x+y>=aa+bb,lambda x,y,z:z>=pure)]
        yield [label,cutoff,eligible,aa,bb,pure,len(change)," ".join(change) or "-",str(n),
               *[round(100*k/n,7) if n and eligible else -1 for k in hits]]


def rows():
    sheets,_ = test.fake.aside.setup()
    for name,space,pages,_,_ in test.fake.sites.sources():
        for r in measure(pages,sheets):
            yield [name,space,*r]


if __name__=="__main__":
    assert outcomes([[a,a],[b]])==Counter({(1,0,1):1,(0,0,0):2})
    data = list(rows())
    with (grid.ROOT/"meaning/star-winners.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule cutoff valid aa bb pure count changes total pairs runs".split())
        wr.writerows(data)
    for r in data:
        print(*r[:9],*r[10:])
    print(data[0][9])
