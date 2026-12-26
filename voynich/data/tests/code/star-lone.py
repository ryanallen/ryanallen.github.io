"""Exact counts when isolated occurrences stay on the page or in the paragraph."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import groupby,product
from math import prod

import grid

para = importlib.import_module("star-double-paragraphs")
pair = ("qokeey","qokeedy")


def layout(row):
    return frozenset(j for j in range(len(row)-1) if row[j] and row[j+1])


def choices(row,limit):
    fixed = layout(row)
    taken = set(fixed)|{j+1 for j in fixed}
    runs = sum(i-1 not in taken for i in taken)
    free = Counter({(0,False):1})
    for i in range(len(row)):
        new = Counter()
        for (count,last),ways in free.items():
            new[count,False] += ways
            if count<limit and not last and taken.isdisjoint((i-1,i,i+1)):
                new[count+1,True] += ways
        free = new
    tally = Counter()
    for (count,_),n in free.items():
        tally[count,int(runs>=2 or (runs==1 and count>0))] += n
    return tally


def single(row):
    f = layout(row)
    return sum(row)-len(set(f)|{j+1 for j in f})


def score(row):
    return int(bool(layout(row)) and sum(1 for k,_ in groupby(row) if k)>1)


def unit(rows):
    target = sum(map(single,rows))
    dist = Counter({(0,0):1})
    for row in rows:
        new = Counter()
        for (a,b),k in choices(row,target).items():
            for (i,j),m in dist.items():
                if a+i<=target:
                    new[a+i,b+j] += k*m
        dist = new
    return sum(map(score,rows)),Counter({j:m for (i,j),m in dist.items() if i==target})


def combine(parts):
    dist = Counter({0:1})
    obs = 0
    for k,ways in parts:
        obs += k
        new = Counter()
        for a,i in dist.items():
            for b,j in ways.items():
                new[a+b] += i*j
        dist = new
    assert dist[obs]>0
    return obs,dist


def result(units,ignore="-"):
    sheets = [combine(v for l,v in u.items() if l!=ignore) for s,u in sorted(units.items())]
    high = max(k for k,_ in sheets)
    total,counts = combine(sheets)
    possible = sum(counts.values())
    lower = prod(sum(n for j,n in dist.items() if j<high) for _,dist in sheets)
    mean = sum(j*n for j,n in counts.items())/possible
    return [*[k for k,_ in sheets],total,high,round(mean,6),str(possible),
            round(100*sum(n for j,n in counts.items() if j>=total)/possible,8),
            round(100*(possible-lower)/possible,8)]


def rows():
    sheet,_ = importlib.import_module("star-sheet-fake").aside.setup()
    paragraph = para.paragraphs()
    refs = {(r["source"],r["spaces"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-groups.tsv")
            if r["move"]=="Singles" and r["lines"]=="All"}
    for source,spaces,pages,_,_ in para.sites.sources():
        for kind in ("Page","Paragraph"):
            groups = defaultdict(list)
            for p,s in sorted(sheet.items()):
                for l,_,a in pages[p]:
                    groups[s,p if kind=="Page" else paragraph[l]].append([w in pair for w in a])
            units = defaultdict(dict)
            for (s,l),parts in groups.items():
                units[s][l] = unit(parts)
            main = result(units)
            ref = refs[source,spaces]
            assert main[:4]==[int(ref[k]) for k in ("t1","t2","t5","t6")]
            yield [source,spaces,kind,"-",*main]
            if kind=="Paragraph":
                for u in units.values():
                    for l,(k,_) in u.items():
                        if k:
                            yield [source,spaces,kind,l,*result(units,l)]


def check():
    for n in range(1,10):
        counts = defaultdict(Counter)
        for row in product([0,1],repeat=n):
            counts[layout(row)][single(row),score(row)] += 1
        for row in product([0,1],repeat=n):
            assert choices(row,n)==counts[layout(row)]


if __name__=="__main__":
    check()
    data = list(rows())
    with (grid.ROOT/"meaning/star-lone.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces unit omit t1 t2 t5 t6 total high mean ways hits wins".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[3]=="-" or r[:2]==["ZL","Closed"]:
            print(*r[:11],*r[-2:])
