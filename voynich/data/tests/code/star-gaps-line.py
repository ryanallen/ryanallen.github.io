"""Count placements conditional on how many marks are on each clear stretch."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import product
from math import comb

import grid

marked = importlib.import_module("star-marked")
lone = importlib.import_module("star-lone")


def ways(n,k):
    if k<3:
        return 0
    separate = comb(n-k+1,k)
    together = n-k+1
    return comb(n,k)-separate-together


def measure(sheets,pages,pair,omit):
    parts = defaultdict(dict)
    size = marks = count = 0
    for p,s in sheets.items():
        for l,i,row in pages[p]:
            if l in omit:
                continue
            flags = [w in pair for w in row]
            n,k = len(row),sum(flags)
            yes = ways(n,k)
            assert lone.score(flags)<=yes
            if yes:
                size += n
                marks += k
                count += 1
                parts[s][l,i] = lone.score(flags),Counter({1:yes,0:comb(n,k)-yes})
        if not parts[s]:
            parts[s][p] = (0,Counter({0:1}))
    r = lone.result(parts)
    return [count,size,marks,*r[:7],*r[-2:]]


def readings(sheets):
    for name,space,pages,_,_ in marked.forms.sites.sources():
        yield name,space,"Plain",pages,lone.pair
    for label,space,d in marked.forms.sources():
        if label=="Stars":
            yield "RF",space,"Three",marked.select(d,sheets),(*lone.pair,marked.c)


def rows():
    sheets,_ = marked.groups.prev.omit.fake.aside.setup()
    omit = {r["line"] for r in grid.read_tsv(grid.ROOT/"meaning/star-shared-lines.tsv") if not int(r["strict"])}
    assert len(omit)==4
    ref = {(r["source"],r["spaces"],r["rule"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-marked.tsv")}
    for name,space,kind,pages,pair in readings(sheets):
        for mode,drop in [("All",set()),("Omit",omit)]:
            scores = measure(sheets,pages,pair,drop)
            if not drop:
                assert scores[3:7]==[int(ref[name,space,kind][k]) for k in ("t1","t2","t5","t6")]
            yield [name,space,kind,mode,*scores]


if __name__=="__main__":
    for n in range(1,13):
        counted = Counter(sum(row) for row in product([False,True],repeat=n) if lone.score(row))
        assert all(counted[k]==ways(n,k) for k in range(n+1))
    data = list(rows())
    with (grid.ROOT/"meaning/star-gaps-line.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule use stretches size marks t1 t2 t5 t6 total high mean hits wins".split())
        wr.writerows(data)
    for r in data:
        print(*r)
