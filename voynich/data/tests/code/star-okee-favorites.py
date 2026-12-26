"""Assign meaningless favorite endings to the same beginnings."""
from collections import Counter
import csv
import importlib
from random import Random
from statistics import mean

import grid

control = importlib.import_module("star-okee-german")
prior = control.prior


def inputs():
    books = prior.prior.old.samples()
    sizes = {s:sum(map(sum,table.values())) for s,table in books["Book",0].items()}
    for (name,seed),book in books.items():
        yield name,seed,book
    for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        label,pages = control.stack.german(path,True)
        if len(pages)<10:
            continue
        choices = [(w[:-1],True) if w.endswith("en") else (w,False)
                   for page in pages for line in page for w in line
                   if (w.endswith("e") and len(w)>1) or (w.endswith("en") and len(w)>2)]
        if len(choices)>=909:
            yield label,0,control.sections(choices[:909],sizes)


def scores(data,rng):
    totals = Counter()
    for words in data.values():
        for x,v in words.items():
            totals[x] += sum(v)
    top = set(sorted(totals,key=lambda x:(-totals[x],x))[:10])
    def one(book):
        yield prior.score(book)[1][3]
        small = {s:{k:v for k,v in g.items() if k not in top} for s,g in book.items()}
        if all(small.values()):
            yield prior.score(small)[1][3]
    actual = list(one(data))
    p = sum(v[0] for g in data.values() for v in g.values())/sum(totals.values())
    tests = []
    for i in range(16):
        favorite = {x:rng.random()<p for x in sorted(totals)}
        independent,routine = {},{}
        for s,words in data.items():
            independent[s],routine[s] = {},{}
            for x,v in words.items():
                n = sum(v)
                base = chosen = 0
                for j in range(n):
                    a = rng.random()<p
                    base += a
                    chosen += favorite[x] if rng.random()<.9 else a
                independent[s][x] = (base,n-base)
                routine[s][x] = (chosen,n-chosen)
        tests.append([list(one(k)) for k in (independent,routine)])
    for i,score in enumerate(actual):
        values = [[pair[j][i] for pair in tests] for j in range(2)]
        yield ["All" if i==0 else "Omit",sum(n for x,n in totals.items() if i==0 or x not in top),
               score,*[round(mean(v),9) for v in values],*[sum(t>=score for t in v) for v in values]]


def rows():
    rng = Random(761)
    check = {(r["rule"],int(r["seed"])):float(r["gain"]) for r in grid.read_tsv(grid.ROOT/"meaning/star-okee-hold.tsv")
             if r["omit"]=="-" and r["rule"]!="Mixed"}
    check.update({(r["file"],0):float(r["gain"]) for r in grid.read_tsv(grid.ROOT/"meaning/star-okee-german.tsv")
                  if r["rule"]=="All"})
    for label,seed,data in inputs():
        for row in scores(data,rng):
            if row[0]=="All":
                assert row[2]==check[label,seed]
            yield [label,seed,*row]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-favorites.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("file seed mode words actual random favorite first second".split())
        wr.writerows(data)
    print(len(data))
    for mode in ("All","Omit"):
        for kind in ("Book","German","Usual","Both"):
            use = [r for r in data if r[0].startswith(kind) and r[2]==mode]
            print(mode,kind,len(use),[round(mean(r[i] for r in use),6) for i in (3,4,5,6)],
                  [sum(r[i] for r in use) for i in (7,8)],sum(r[6]>=r[4] for r in use))
