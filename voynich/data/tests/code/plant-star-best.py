"""Give each fake its strongest intact sheet before comparing all triples."""
from itertools import combinations
from statistics import mean
import importlib
leaves = importlib.import_module("plant-star-leaves")
m = importlib.import_module("plant-star-mood")
home = leaves.home


def score(pages,groups):
    comp = home.comparisons(pages,groups)
    results = {t:home.measure(comp,t) for t in combinations(comp[0],3)}
    candidates = {s:tuple(ps) for s,ps in groups.items() if s.startswith("T")}
    s = max(candidates,key=lambda s:results[candidates[s]][3])
    trio = candidates[s]
    full = results[trio]
    ranks = [sum(v[j]>=full[j] for v in results.values()) for j in (0,3)]
    cross = [r[4] for r in leaves.across(comp,trio)]
    return [s,full[0],full[3],*ranks,round(mean(cross),5),round(min(cross),5)]


def rows():
    for label,js in (("Usual",m.original),("More",m.larger)):
        try:
            m.bath.made.script = js
            for src,num,pages,groups in m.samples(range(895000,897400,100)):
                if num or label=="Usual":
                    yield [src,num,label if num else "Book",*score(pages,groups)]
        finally:
            m.bath.made.script = m.original


if __name__=="__main__":
    data = list(rows())
    home.save("plant-star-best","source run setting sheet home extra rank lead cross low",data)
    for ref in data[:3]:
        print(*ref)
        for label in ("Usual","More"):
            sub = [r for r in data if r[2]==label]
            print(label,len(sub),sum(r[6]==1 for r in sub),sum(r[7]==1 for r in sub),
                  sum(r[8]>=ref[8] for r in sub),sum(r[6]==r[7]==1 for r in sub),
                  sum(r[6]==r[7]==1 and r[8]>=ref[8] for r in sub))
