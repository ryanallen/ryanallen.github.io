"""Compare the orders of seven entries containing nine words.

    python tools/labels-choice.py sources/corpora
"""
from collections import Counter
import csv
from functools import lru_cache
import grid
import importlib
from itertools import combinations
from math import factorial
from rapidfuzz.distance.Levenshtein import distance

runs=importlib.import_module("labels-runs")


def close(a,b):
    return int(distance(a,b)<=1)


def counts(entries):
    n=len(entries)
    same=sum(close(a,b) for e in entries for a,b in zip(e,e[1:]))
    links=[[int(i!=j)*close(e[-1],f[0]) for j,f in enumerate(entries)] for i,e in enumerate(entries)]
    available=sum(map(sum,links))
    actual=same+sum(links[i][i+1] for i in range(n-1))

    @lru_cache(None)
    def ways(last,left):
        if not left:
            return Counter({same:1})
        hist=Counter()
        for j in range(n):
            if left & (1<<j):
                for k,v in ways(j,left^(1<<j)).items():
                    hist[k+links[last][j]]+=v
        return hist

    order=Counter()
    for j in range(n):
        order.update(ways(j,((1<<n)-1)^(1<<j)))
    assert sum(order.values())==factorial(n)
    assert sum(k*v for k,v in order.items())==factorial(n-1)*(same*n+available)
    return same,available,actual,round(same+available/n,5),sum(v for k,v in order.items() if k>=actual)


def main():
    rows=[]
    for p,i,entries,groups in runs.blocks():
        for j in range(len(entries)-6):
            window=entries[j:j+7]
            words=sum(window,[])
            if len(words)!=9:
                continue
            pairs=sum(close(a,b) for a,b in combinations(words,2))
            same,possible,actual,mean,tail=counts(window)
            _,links,score,loose,tail9=counts([[w] for w in words])
            assert links==2*pairs and score==actual
            rows.append([p,i+j," / ".join(" ".join(e) for e in window),pairs,same,possible,
                         actual,mean,tail,loose,tail9])
    assert len(rows)==25
    rows.sort(key=lambda r:(r[8],r[10]))
    for r in rows[:5]:
        print(*r)
    pool,=[r for r in rows if r[0]=="f75v"]
    assert pool[8]==288 and pool[10]==8448
    for ix,n in [(3,0),(5,0),(8,5040),(10,362880)]:
        print(ix,Counter(r[ix] for r in rows))
        if n:
            print(min(r[ix] for r in rows)*25/n)
    with (grid.ROOT/"meaning/labels-choice.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page start entries pairs inside choices actual expected high loose free".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
