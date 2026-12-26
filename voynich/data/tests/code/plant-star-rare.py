"""Repeat distinct spelling checks on the same intact sheet of each fake."""
from collections import defaultdict
import importlib
m = importlib.import_module("plant-star-mood")
test = importlib.import_module("plant-star-favorites")


def scores(pages,groups):
    def compare(start,ref):
        return {r[0]:r[-2:] for r in test.rates(pages,groups,start,320,ref) if r[1:3]==["Once",10]}
    a = compare(0,190)
    b = compare(190,320)
    assert set(a)==set(b) and len(a)==4
    for s in a:
        yield [s,*a[s],*b[s]]


def rows():
    for label,js in (("Usual",m.original),("More",m.larger)):
        try:
            m.bath.made.script = js
            for src,num,pages,groups in m.samples(range(910000,912400,100)):
                if num or label=="Usual":
                    for row in scores(pages,groups):
                        yield [src,num,label if num else "Book",*row]
        finally:
            m.bath.made.script = m.original


if __name__=="__main__":
    data = list(rows())
    test.home.save("plant-star-rare","source run setting sheet lead low later least",data)
    for ref in (r for r in data if r[2:4]==["Book","T1"]):
        print(*ref)
        for label in ("Usual","More"):
            by = defaultdict(list)
            for r in data:
                if r[2]==label:
                    by[r[1]].append(r)
            assert len(by)==24 and all(len(group)==4 for group in by.values())
            print(label,[sum(any(all(r[i]>=ref[i] for i in idx) for r in group) for group in by.values())
                         for idx in ((4,),(6,),(4,6),(4,5,6,7))])
