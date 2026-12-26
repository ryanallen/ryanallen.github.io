"""Reorder the lengths of the seven lower groups on 108v."""
from collections import defaultdict
import csv
from fractions import Fraction
from functools import lru_cache
import importlib
from itertools import permutations
from math import prod

import grid

marks = importlib.import_module("star-breaks")
lone = marks.lone


def rows():
    sheet,_ = importlib.import_module("star-sheet-fake").aside.setup()
    paragraph = lone.para.paragraphs()
    refs = {(r["source"],r["spaces"],r["starts"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-breaks.tsv")
            if r["rule"]=="Stars"}
    for name,space,pages,_,_ in lone.para.sites.sources():
        groups = defaultdict(list)
        lower = defaultdict(list)
        for page,s in sorted(sheet.items()):
            for l,_,a in pages[page]:
                row = [w in lone.pair for w in a]
                i = int(l.split(".")[1])
                if page==marks.p and i>=30:
                    lower[i].append(row)
                else:
                    groups[s,paragraph[l]].append(row)
        units = defaultdict(list)
        for (s,l),parts in groups.items():
            units[s].append(lone.unit(parts))
        base = {s:lone.combine(parts) for s,parts in units.items()}

        @lru_cache(None)
        def segment(i,j):
            return lone.unit([r for k in range(i,j) for r in lower[k]])

        def measure(first,stop,lengths):
            parts = []
            i = first
            for size in lengths:
                parts.append(segment(i,i+size))
                i += size
            assert i==stop
            hits = sum(k>0 for k,_ in parts)
            selected = [base[sheet[marks.p]],segment(30,first),*parts,segment(stop,54)]
            scores = [v for s,v in base.items() if s!=sheet[marks.p]]+[lone.combine(selected)]
            peak = max(k for k,_ in scores)
            below = prod(Fraction(sum(v for k,v in d.items() if k<peak),sum(d.values())) for _,d in scores)
            return hits,1-below

        for tag,bounds in marks.divisions():
            if tag!="Stars":
                continue
            ref = refs[name,space," ".join(map(str,bounds))]
            first = bounds[7]
            stop = 53 if bounds[-1]==53 else 54
            sizes = tuple(j-i for i,j in zip(bounds[7:14],bounds[8:14]+[stop],strict=True))
            hits,chance = measure(first,stop,sizes)
            assert round(100*float(chance),8)==float(ref["wins"])
            draws = [measure(first,stop,r) for r in sorted(set(permutations(sizes)))]
            yield [name,space,first,stop-1," ".join(map(str,sizes)),hits,round(100*float(chance),8),len(draws),
                   sum(h>=hits for h,p in draws),sum(p<=chance for h,p in draws),
                   sum(h>=hits and p<=chance for h,p in draws),round(100*float(min(p for h,p in draws)),7),
                   round(100*float(max(p for h,p in draws)),7)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-length-order.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces first last lengths hits chance tries spread low both least most".split())
        wr.writerows(data)
    for r in data:
        print(*r)
