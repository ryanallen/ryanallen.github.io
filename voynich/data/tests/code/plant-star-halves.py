"""Keep the words on each page and compare equal early and late samples."""
import importlib
from statistics import fmean
from itertools import islice
from collections import Counter
import random

home = importlib.import_module("plant-star-home")


def split(pages,groups):
    stars = [p for s,ps in groups.items() if s.startswith("T") for p in ps]
    words = {p:[w for line in home.bath.inside.books.take(pages[p],320) for w in line] for p in stars}
    counts = Counter(w for ws in words.values() for w in ws if w.isalpha())
    top = set(sorted(counts,key=lambda w:(-counts[w],w))[:10])
    return {p:[w if w.isalpha() and w not in top else None for w in ws[:130]+ws[190:]] for p,ws in words.items()}


def scores(parts,groups):
    samples = {p:(set(a[:130])-{None},set(a[130:])-{None}) for p,a in parts.items()}
    for s,ps in groups.items():
        if not s.startswith("T"):
            continue
        pairs = [(p,q) for p in ps for q in ps if p[:-1]!=q[:-1]]
        other = [q for q in samples if q not in ps]
        def gap(i,j):
            def found(p,q):
                a = samples[p][i]
                return 100*len(a & samples[q][j])/len(a)
            base = {p:fmean(found(p,r) for r in other) for p in ps}
            return fmean(found(p,q)-base[p] for p,q in pairs)
        a,b,c,d = gap(0,0),gap(1,1),gap(0,1),gap(1,0)
        yield [s,*[round(x,5) for x in (a,b,c,d,(a+b-c-d)/2)]]


def rows():
    for src,_,pages,groups in islice(home.bath.samples(),3):
        parts = split(pages,groups)
        actual = list(scores(parts,groups))
        rng = random.Random(886)
        tries = {r[0]:[] for r in actual}
        for _ in range(999):
            for a in parts.values():
                rng.shuffle(a)
            for s,*v in scores(parts,groups):
                tries[s].append(v[-1])
        best = list(map(max,zip(*tries.values())))
        for s,*v in actual:
            yield [src,s,*v,round(fmean(tries[s]),5),sum(x>=v[-1] for x in tries[s]),sum(x>=v[-1] for x in best)]


if __name__=="__main__":
    data = list(rows())
    home.save("plant-star-halves","source sheet early late forward back difference shuffled higher any",data)
    for r in data:
        print(*r)
