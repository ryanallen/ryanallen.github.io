"""Compare the same number of word choices on each of seven sheets."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import combinations,product
from math import comb,prod
from statistics import mean

import grid

made = importlib.import_module("star-bath-fake")


def measure(counts,group,n):
    if min(map(sum,counts.values()))<n:
        return [-1,-1]
    odds = {s:[comb(x,i)*comb(y,n-i) for i in range(n+1)] for s,(x,y) in counts.items()}
    total = prod(comb(x+y,n) for x,y in counts.values())
    assert prod(sum(v) for v in odds.values())==total
    def above(a,b):
        def all_at_least(g,k):
            return prod(sum(odds[s][k:]) for s in g)
        return sum((all_at_least(a,k)-all_at_least(a,k+1))*prod(sum(odds[s][:k]) for s in b)
                   for k in range(1,n+1))
    other = counts.keys()-group
    good = above(group,other)
    reverse = above(other,group)
    assert good+reverse<=total
    return [round(100*k/total,8) for k in (good,reverse)]


def rows():
    trial,sheets,bath = made.context()
    left = {sheets[p] for p in bath}
    def one(r):
        rule,seed = r["rule"],int(r["seed"])
        pages = trial(seed,rule)
        assert list(map(str,made.report(pages,sheets,bath)))==list(r.values())[2:]
        data = made.okee.counts(pages,sheets)
        counts = {k:v.get("okee",(0,0)) for k,v in data.items() if k!="T2"}
        assert len(counts)==7
        out = []
        for group in ([left] if seed else combinations(sorted(counts),4)):
            g = set(group)
            for n in (5,3):
                out.append([rule,seed,int(g==left)," ".join(sorted(g)),n,min(map(sum,counts.values())),
                            *measure(counts,g,n),*(f"{x}/{x+y}" for x,y in counts.values())])
        return out
    with ThreadPoolExecutor(2) as pool:
        for batch in pool.map(one,grid.read_tsv(grid.ROOT/"meaning/star-bath-fake.tsv")):
            yield from batch


if __name__=="__main__":
    # For tiny piles check the full set of possible draws directly.
    tiny = dict(a=(1,2),b=(2,1),c=(1,3))
    cases = list(product(*(list(combinations([1]*x+[0]*y,2)) for x,y in tiny.values())))
    assert measure(tiny,{"a","b"},2)==[round(100*sum(fn(sum(a),sum(b),sum(c)) for a,b,c in cases)/len(cases),8)
                                      for fn in (lambda x,y,z:min(x,y)>z,lambda x,y,z:max(x,y)<z)]
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-equal.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed actual first draw small above below m1 m2 m4 m5 t1 t5 t6".split())
        wr.writerows(data)
    print(len(data))
    for n in (5,3):
        book = next(r for r in data if r[0]=="Book" and r[2] and r[4]==n)
        print(book)
        for rule in ("Book","Usual","Both"):
            use = [r for r in data if r[0]==rule and r[4]==n and r[6]>=0]
            print(rule,len(use),round(mean(r[6] for r in use),6),
                  sum(r[6]>=book[6] for r in use),sum(r[6]+r[7]>=book[6]+book[7] for r in use))
