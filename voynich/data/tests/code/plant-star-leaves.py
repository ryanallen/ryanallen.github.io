"""Separate the front and back of one leaf from matches between leaves."""
from itertools import combinations, islice
from statistics import mean
import importlib
home = importlib.import_module("plant-star-home")


def across(comp,trio):
    stars,_,match = comp
    outside = [q for q in stars if q not in trio]
    data = []
    for p in trio:
        other = [q for q in trio if q[:-1]!=p[:-1]]
        assert len(other) in (1,2)
        away = mean(match[p,q] for q in outside)
        for q in other:
            data.append([p,q,match[p,q]*100/320,away*100/320,(match[p,q]-away)*100/320])
    assert len(data)==4
    return data


def rows():
    for src,_,pages,groups in islice(home.bath.samples(),3):
        comp = home.comparisons(pages,groups)
        allsets = [home.measure(comp,t) for t in combinations(comp[0],3)]
        for s,trio in groups.items():
            if s.startswith("T"):
                full = home.measure(comp,trio)
                rank = [sum(r[i]>=full[i] for r in allsets) for i in (0,3)]
                data = across(comp,trio)
                data.append(["Mean","Mean",*[mean(vals) for vals in list(zip(*data))[2:]]])
                for a,b,*vals in data:
                    yield [src,s,a,b,*[round(v,5) for v in vals],*rank]


if __name__=="__main__":
    data = list(rows())
    home.save("plant-star-leaves","source sheet page ref cross away gap rank lead",data)
    for row in data:
        if row[2]=="Mean" or row[1]=="T1":
            print(*row)
