"""Compare words on just one group of star pages with overall vocabulary overlap."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import combinations
from statistics import mean

import grid

fake = importlib.import_module("star-sheet-fake")


def groups(lists, target):
    where = defaultdict(set)
    for p,words in lists.items():
        for w in words:
            where[w].add(p)
    freq = Counter(tuple(sorted(pages)) for pages in where.values())
    pairs = {pair:len(lists[p]&lists[q])/len(lists[p]|lists[q])
             for pair in combinations(sorted(lists),2) for p,q in [pair]}
    scores = {}
    for pages in combinations(sorted(lists),3):
        edges = list(combinations(pages,2))
        scores[pages] = (freq[pages]+sum(freq[e] for e in edges),mean(pairs[e] for e in edges))
    n,j = scores[target]
    assert len(scores)==364
    other = [pairs[e] for e in combinations(target,2) if target[2] in e]
    return [n,n-freq[target[:2]],freq[target],max(a for a,b in scores.values()),
            sum(a>=n for a,b in scores.values()),round(j,7),round(mean(other),7),
            round(max(b for a,b in scores.values()),7),sum(b>=j-1e-12 for a,b in scores.values())]


def rows():
    sheets,exclude,trial = fake.context()
    target = tuple(sorted(p for p,s in sheets.items() if s=="T2"))
    assert target==("f104r","f104v","f115v")
    def measure(name,space,seed,pages):
        out = []
        for mode,gone in [("All",set()),("Omit",exclude)]:
            lists = {p:{w for line,_,a in pages[p] if line not in gone for w in a} for p in sheets}
            out.append([name,space,seed,mode,*groups(lists,target)])
        return out
    for name,space,pages,_,_ in fake.sites.sources():
        yield from measure(name,space,0,pages)
    def make(seed):
        return measure("Shared","Closed",seed,trial(("Shared",seed)))
    with ThreadPoolExecutor(3) as pool:
        for pair in pool.map(make,[684000+100*j for j in range(32)]):
            yield from pair


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-three.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source space seed lines only across three most rank overlap halves top place".split())
        wr.writerows(data)
    for r in data[:12]:
        print(*r)
    for j in (0,1):
        fakes = data[12+j::2]
        print(data[j][3],[(i,sum(r[i]>=data[j][i] for r in fakes)) for i in (4,5,6,7,9,10,11)])
        print("Any trio over T2",sum(r[7]>=data[j][4] for r in fakes),sum(r[11]>=data[j][9] for r in fakes))
