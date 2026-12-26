"""Count shared pair opportunities on a line before checking order."""
from itertools import permutations
from statistics import mean
import csv
import importlib
import numpy as np
import grid
import texts_all

test = importlib.import_module("plant-star-sheet")
fake = test.fake


def count(lines,pairs,rng):
    scores = np.zeros(200,int)
    eligible = 0
    for ws in lines:
        if not any(p in pairs for p in permutations(set(ws),2)):
            continue
        eligible += 1
        table = np.array([[(x,y) in pairs for y in ws] for x in ws],bool)
        groups = {}
        for j in range(1,len(ws)):
            if ws[j].isalpha():
                groups.setdefault((ws[j-1].endswith("y"),ws[j].endswith("y")),[]).append(j)
        arr = np.tile(np.arange(len(ws)),(200,1))
        for g in groups.values():
            if len(g)>1:
                arr[1:,g] = arr[0,g][rng.random((199,len(g))).argsort(axis=1)]
        scores += table[arr[:,:-1],arr[:,1:]].any(axis=1)
    return eligible,scores


def scores(pages,sheets):
    rng = np.random.default_rng(864)
    names = sorted({sheets[p] for p in pages})
    by = {s:[p for p in pages if sheets[p]==s] for s in names}
    cuts = {p:test.prior.inside.books.take(lines,320) for p,lines in pages.items()}
    refs = {s:{(x,y) for p in by[s][:3] for ws in cuts[p] for x,y in zip(ws,ws[1:])
               if x!=y and x.isalpha() and y.isalpha()} for s in names}
    result = {}
    for s in names:
        lines = [ws for p in by[s] for ws in cuts[p]]
        capacity = 0
        total = np.zeros(200,int)
        for other in names:
            if other==s:
                continue
            n,z = count(lines,refs[other],rng)
            capacity += n
            total += z
        before = float(total[1:].mean())
        assert capacity>0
        result[s] = [len(lines)*3,capacity,int(total[0]),round(before,4),round(100*capacity/(3*len(lines)),4),
                     round(100*int(total[0])/capacity,4),round(100*(int(total[0])-before)/capacity,4),
                     int((total[1:]>=total[0]).sum())]
    for s,v in result.items():
        yield [s,*v,round(mean(u[-2] for key,u in result.items() if key!=s)-v[-2],4)]


def rows():
    sheets = {r["page"]:r["sheet"] for r in texts_all.R}
    for src,num,pages in test.prior.writer.samples(range(870000,873200,100)):
        for r in scores(pages,sheets):
            yield [src,num,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-chances.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run sheet lines chances hits expected could used extra high gap".split())
        wr.writerows(data)
    high = {}
    for r in data:
        if r[1]:
            high[r[1]] = max(high.get(r[1],0),r[-1])
    for r in data[:12]:
        print(*r,sum(x>=r[-1] for x in high.values()))
