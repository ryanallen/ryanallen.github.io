"""Place marked words among line positions with matching visible features."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import combinations,product
import re

import grid

line = importlib.import_module("star-gaps-line")
modes = ["Free","Edges","Q","Length","Q length","Together"]


def exact(row,pair,rule):
    flags = [w in pair for w in row]
    bins = defaultdict(list)
    for j,w in enumerate(row):
        first = w.startswith("q") if rule in ("Q","Q length","Together") else None
        size = len(re.sub(r"@[0-9]{3}","?",w)) if rule in ("Length","Q length","Together") else None
        edge = j if rule in ("Edges","Together") and j in (0,len(row)-1) else None
        bins[first,size,edge].append(j)
    ways = Counter()
    moves = [combinations(slots,sum(flags[j] for j in slots)) for slots in bins.values()]
    for assignment in product(*moves):
        placed = [False]*len(row)
        for group in assignment:
            for j in group:
                placed[j] = True
        ways[line.lone.score(placed)] += 1
    yes = line.lone.score(flags)
    assert ways[yes]>0
    if rule=="Free":
        assert ways[1]==line.ways(len(row),sum(flags))
    return yes,ways


def measure(sheets,pages,pair,drop,rule):
    units = defaultdict(dict)
    free = mutable = locked = 0
    for p,s in sorted(sheets.items()):
        for l,i,row in pages[p]:
            if l in drop or not line.ways(len(row),sum(w in pair for w in row)):
                continue
            obs,counts = exact(row,pair,rule)
            units[s][l,i] = obs,counts
            free += 1
            mutable += len(counts)>1
            locked += obs and len(counts)==1
        if not units[s]:
            units[s][p] = 0,Counter({0:1})
    r = line.lone.result(units)
    return [free,mutable,locked,*r[4:7],*r[-2:]]


def rows():
    sheets,_ = line.marked.groups.prev.omit.fake.aside.setup()
    omit = {r["line"] for r in grid.read_tsv(grid.ROOT/"meaning/star-shared-lines.tsv") if not int(r["strict"])}
    ref = {(r["source"],r["spaces"],r["rule"],r["use"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-gaps-line.tsv")}
    for name,space,kind,pages,pair in line.readings(sheets):
        for mode,drop in [("All",set()),("Omit",omit)]:
            key = name,space,kind,mode
            for rule in modes:
                result = measure(sheets,pages,pair,drop,rule)
                if rule=="Free":
                    assert result[-2:]==[float(ref[key][k]) for k in ("hits","wins")]
                yield [*key,rule,*result]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-lines-fixed.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule use keep original change locked total high mean hits wins".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[1]=="Closed" and (r[3]=="All" or r[0]=="ZL"):
            print(*r)
