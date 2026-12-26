"""Rank the remaining groups of three after removing one sheet at a time."""
from itertools import combinations, islice
from statistics import fmean
import importlib
test = importlib.import_module("plant-star-baseline")


def scores(table,drop):
    sub = {(a,b):v for (a,b),v in table.items() if a not in drop and b not in drop}
    stars = sorted({p for pair in sub for p in pair})
    assert len(stars)==9
    for trio in combinations(stars,3):
        parts = [[],[],[]]
        for (a,b),v in sub.items():
            parts[(a in trio)+(b in trio)].append(v)
        assert list(map(len,parts))==[15,18,3]
        c,b,a = map(fmean,parts)
        yield trio,[round(x,5) for x in (a,b,c,a+c-2*b)]


def rows():
    for src,_,pages,groups in islice(test.home.bath.samples(),3):
        table = test.similarities(pages,groups)
        sheets = {s:tuple(sorted(ps)) for s,ps in groups.items() if s.startswith("T")}
        for s,drop in sheets.items():
            ranked = dict(scores(table,drop))
            assert len(ranked)==84
            for k,t in sheets.items():
                if k!=s:
                    r = ranked[t]
                    yield [src,s,k,*r,sum(v[-1]>=r[-1] for v in ranked.values())]


if __name__=="__main__":
    data = list(rows())
    test.home.save("plant-star-minus","source drop sheet inside between outside score rank",data)
    for row in data:
        if row[2] in ("T1","T2"):
            print(*row)
