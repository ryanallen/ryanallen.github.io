"""Cancel an additive effect from either page when comparing groups of three."""
from itertools import combinations, islice
from collections import Counter
from statistics import fmean
import importlib
home = importlib.import_module("plant-star-home")


def similarities(pages,groups):
    stars = [p for s,ps in groups.items() if s.startswith("T") for p in ps]
    ws = {p:[w for line in home.bath.inside.books.take(pages[p],320) for w in line if w.isalpha()] for p in stars}
    counts = Counter(w for a in ws.values() for w in a)
    top = set(sorted(counts,key=lambda w:(-counts[w],w))[:10])
    words = {p:set(a)-top for p,a in ws.items()}
    return {(a,b):200*len(words[a]&words[b])/(len(words[a])+len(words[b])) for a,b in combinations(stars,2)}


def compare(table):
    stars = sorted({p for pair in table for p in pair})
    assert len(table)==66 and len(stars)==12
    shift = {p:i*i-7*i for i,p in enumerate(stars)}
    for trio in combinations(stars,3):
        parts = [[],[],[]]
        check = [[],[],[]]
        for (a,b),v in table.items():
            i = (a in trio)+(b in trio)
            parts[i].append(v)
            check[i].append(v+shift[a]+shift[b])
        assert list(map(len,parts))==[36,27,3]
        outside,between,inside = map(fmean,parts)
        score = inside+outside-2*between
        x,y,z = map(fmean,check)
        assert abs(score-(x+z-2*y))<1e-9
        yield trio,[round(v,5) for v in (inside,between,outside,score)]


def ranks(pages,groups):
    names = {tuple(sorted(ps)):s for s,ps in groups.items() if s.startswith("T")}
    data = list(compare(similarities(pages,groups)))
    for trio,r in data:
        rank = [sum(values[i]>=r[i] for _,values in data) for i in (0,3)]
        yield [names.get(trio,"Mixed"),",".join(trio),*r,*rank]


if __name__=="__main__":
    data = [[src,*r] for src,_,pages,groups in islice(home.bath.samples(),3) for r in ranks(pages,groups)]
    home.save("plant-star-baseline","source sheet trio inside between outside score raw rank",data)
    for r in data:
        if r[1]!="Mixed" or r[-1]==1:
            print(*r)
