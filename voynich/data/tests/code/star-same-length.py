"""Match word lengths before comparing the number of spellings on star sheets."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from math import comb

import grid
import numpy as np

fake = importlib.import_module("star-sheet-fake")
variety = importlib.import_module("star-variety")


def expected(c,take):
    if not take:
        return 0.
    n = sum(c.values())
    assert take<=n
    total = comb(n,take)
    return sum(1-comb(n-k,take)/total for k in c.values())


def score(sheets,exclude,pages):
    bins = defaultdict(lambda:defaultdict(Counter))
    allwords = defaultdict(Counter)
    for p in sheets:
        for line,_,a in pages[p]:
            if line not in exclude:
                for u in a:
                    bins[p][min(11,len(variety.signs(u)))][u] += 1
                    allwords[p][u] += 1
    take = {i:min(sum(bins[p][i].values()) for p in sheets) for i in range(1,12)}
    n = sum(take.values())
    assert n>0
    values = {p:[expected(allwords[p],n),sum(expected(bins[p][i],k) for i,k in take.items())] for p in sheets}
    a,b = [np.mean([v for p,v in values.items() if (sheets[p]=="T2")==flag],axis=0)
           for flag in (True,False)]
    best = max(sorted(set(sheets.values())),key=lambda s:np.mean([v[1] for p,v in values.items() if sheets[p]==s]))
    return [n," ".join(map(str,take.values())),*[round(x,6) for x in [a[0],b[0],a[0]-b[0],a[1],b[1],a[1]-b[1]]],best]


def rows():
    sheets,exclude,trial = fake.context()
    for name,space,pages,_,_ in fake.sites.sources():
        yield [name,space,0,*score(sheets,exclude,pages)]
    def made(seed):
        return ["Shared","Closed",seed,*score(sheets,exclude,trial(("Shared",seed)))]
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(made,[679000+100*j for j in range(32)])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-same-length.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed size counts sheet other gap equal rest difference best".split())
        wr.writerows(data)
    for row in data[:6]:
        print(*row)
    print("Fake",Counter(r[-1] for r in data[6:]))
    for i in (3,7,10):
        a = np.array([r[i] for r in data[6:]])
        print(i,a.min(),a.mean(),a.max(),sum(a>=data[0][i]))
