"""Equal block sizes and every disjoint three-page reference."""
from itertools import combinations
from math import comb
from statistics import mean
import csv
import importlib
import numpy as np
import grid
import texts_all

test = importlib.import_module("plant-star-sheet")


def scores(pages,sheets):
    ids = list(pages)
    names = sorted({sheets[p] for p in ids})
    by = {s:[i for i,p in enumerate(ids) if sheets[p]==s] for s in names}
    assert sorted(map(len,by.values()))==[3,3,4,4]
    refs,blocks = [],[]
    for p in ids:
        lines = test.prior.inside.books.take(pages[p],320)
        refs.append({(x,y) for ws in lines for x,y in zip(ws,ws[1:]) if x!=y and x.isalpha() and y.isalpha()})
        words = [w for ws in lines for w in ws]
        blocks.append([set(words[j:j+8]) for j in range(0,320,8)])
    available = np.zeros((14,40,14),bool)
    for i,part in enumerate(blocks):
        for j,words in enumerate(part):
            possible = {(a,b) for a in words for b in words if a!=b}
            available[i,j] = [not ref.isdisjoint(possible) for ref in refs]
    chances = [comb(11,3)-comb(11-k,3) for k in range(12)]
    values = {}
    for trio in combinations(range(14),3):
        other = sorted(set(range(14))-set(trio))
        matches = available[list(trio)][:,:,other].sum(axis=2)
        values[trio] = int(np.take(chances,matches).sum())
    check = (0,1,2)
    assert values[check]==sum(int(available[list(check)][:,:,group].any(axis=2).sum())
                              for group in combinations(range(3,14),3))
    denom = 120*comb(11,3)
    rates = {s:100*mean(values[k] for k in combinations(ps,3))/denom for s,ps in by.items()}
    for s,ps in by.items():
        equal = mean(mean(float(available[ps][:,:,q].any(axis=2).mean()) for q in combinations(other,3))
                     for key,other in by.items() if key!=s)
        gap = mean(v for key,v in rates.items() if key!=s)-rates[s]
        totals = [values[k] for k in combinations(ps,3)]
        tied = sum(v*len(totals)<=sum(totals) for v in values.values())
        yield [s,len(ps),round(100*equal,5),round(rates[s],5),tied,round(gap,5)]


if __name__=="__main__":
    sheets = {r["page"]:r["sheet"] for r in texts_all.R}
    data = [[src,num,*r] for src,num,pages in test.prior.writer.samples(range(874000,877200,100))
            for r in scores(pages,sheets)]
    with (grid.ROOT/"meaning/plant-star-trios.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run sheet pages separate together low gap".split())
        wr.writerows(data)
    for r in data[:12]:
        print(*r,len({q[1] for q in data if q[1] and q[-1]>=r[-1]}))
