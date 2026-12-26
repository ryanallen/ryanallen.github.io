"""Keep every place with one of two spellings and mix their labels locally."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import groupby
import random
from statistics import mean

import grid

fake = importlib.import_module("star-sheet-fake")
a,b = "qokeey","qokeedy"


def groups(pages,sheets,mode):
    bins = defaultdict(list)
    for p in sorted(sheets):
        for line,start,words in pages[p]:
            for keep,part in groupby(words,key=lambda u:u in (a,b)):
                if keep:
                    bins[p if mode=="Page" else (p,line,start)].append(list(part))
    result = []
    for rows in bins.values():
        lengths = [len(r) for r in rows if len(r)>1]
        if lengths:
            pool = [u for r in rows for u in r]
            groups = [r for r in rows if len(r)>1]
            result.append((pool,groups,lengths))
    return result


def measure(data,seed=712000,n=4999):
    counts = Counter((x,y) for _,parts,_ in data for r in parts for x,y in zip(r,r[1:]))
    same = counts[a,a]+counts[b,b]
    runs = sum(len(parts) for _,parts,_ in data)
    plain = sum(len(set(r))==1 for _,parts,_ in data for r in parts)
    rng = random.Random(seed)
    checks = []
    for _ in range(n):
        together = pure = 0
        for pool,_,lengths in data:
            selected = rng.sample(pool,sum(lengths))
            start = 0
            for k in lengths:
                r = selected[start:start+k]
                start += k
                together += sum(x==y for x,y in zip(r,r[1:]))
                pure += len(set(r))==1
        checks.append((together,pure))
    return [counts[a,a],counts[a,b],counts[b,a],counts[b,b],same,runs,plain,
            round(mean(x for x,y in checks),5),round(mean(y for x,y in checks),5),
            sum(x>=same for x,y in checks),sum(y>=plain for x,y in checks)]


def rows():
    sheets,_ = fake.aside.setup()
    for name,space,pages,_,_ in fake.sites.sources():
        for mode in ("Page","Line"):
            yield [name,space,mode,*measure(groups(pages,sheets,mode))]


if __name__=="__main__":
    data = list(rows())
    assert data[0][3]==data[0][6]==10
    with (grid.ROOT/"meaning/star-interchange.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces mode aa ab ba bb same runs pure expected mean matches whole".split())
        wr.writerows(data)
    for r in data:
        print(*r)
