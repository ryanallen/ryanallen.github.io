"""Compare paired artificial star books against all three readings."""
from collections import Counter
from statistics import mean
import csv
import importlib
import grid

trial = importlib.import_module("recipe-word-writer")
base = trial.made.code
option = base.replace("new Writer(T,seed);","new Writer(T,seed); w.p.starEndings=true;")


def measure(pages):
    words = Counter()
    doubles = Counter()
    spread = Counter()
    for lines in pages.values():
        current = Counter()
        for ws in lines:
            words.update(ws)
            current.update(x for x,y in zip(ws,ws[1:]) if x==y)
        doubles.update(current)
        spread.update(current.keys())
    return (sum(doubles.values()),len(doubles),max(spread.values(),default=0),len(words))


def samples(js,starts):
    try:
        trial.made.code = js
        for src,num,pages in trial.samples(starts):
            yield src,num,measure(pages)
    finally:
        trial.made.code = base


def rows(starts):
    assert option!=base
    goals = {}
    for mode,js in (("Usual",base),("Favor",option)):
        for src,num,vals in samples(js,starts):
            if not num:
                goals[src] = vals
                if mode=="Usual":
                    yield [src,0,"Book",*vals,*([0]*5)]
            else:
                for copy,goal in goals.items():
                    diff = [abs(x-y) for x,y in zip(vals,goal)]
                    yield [copy,num,mode,*vals,*diff,round(100*mean(x/y for x,y in zip(diff,goal)),6)]


if __name__=="__main__":
    data = list(rows(range(846000,850800,100)))
    with (grid.ROOT/"meaning/recipe-word-switch.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run mode doubles variety spread types count distinct pages words miss".split())
        wr.writerows(data)
    for goal in data[:3]:
        a,b = [[r for r in data if r[0]==goal[0] and r[2]==mode] for mode in ("Usual","Favor")]
        assert len(a)==len(b)==48 and [r[1] for r in a]==[r[1] for r in b]
        print(*goal[:7])
        for group in (a,b):
            print([round(mean(r[i] for r in group),3) for i in (3,4,5,6,11)])
        for op in (int.__lt__,int.__eq__):
            print([sum(op(y[i],x[i]) for x,y in zip(a,b)) for i in range(7,11)])
        print(sum(y[-1]<x[-1] for x,y in zip(a,b)),
              sum(all(u<=v for u,v in zip(y[7:11],x[7:11])) and y[-1]<x[-1] for x,y in zip(a,b)))
