"""Compare within-line trades that preserve the y to q count."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import combinations,product

import grid

line = importlib.import_module("star-gaps-line")


def exact(row,flags,rule):
    slots = defaultdict(list)
    after = [False]+[w.endswith("y") for w in row[:-1]]
    for i,w in enumerate(row):
        start = i==0 and rule in ("Start","Before")
        end = w.endswith("y") and rule!="Free"
        prev = after[i] and rule=="Before"
        slots[start,end,prev].append(i)
    moves = [combinations(js,sum(flags[i] for i in js)) for js in slots.values()]
    scores = Counter()
    for chosen in product(*moves):
        test = [False]*len(row)
        for group in chosen:
            for i in group:
                test[i] = True
        if rule=="Before":
            assert sum(k and v for k,v in zip(after,flags))==sum(k and v for k,v in zip(after,test))
        scores[line.lone.score(test)] += 1
    obs = line.lone.score(flags)
    assert scores[obs]>0
    if rule=="Free":
        assert scores[1]==line.ways(len(row),sum(flags))
    return obs,scores


def measure(sheets,pages,pair,rule):
    units = defaultdict(dict)
    free = change = count = prev = 0
    for p,s in sorted(sheets.items()):
        for l,i,row in pages[p]:
            flags = [w in pair if pair else w.startswith("q") for w in row]
            count += sum(flags[1:])
            prev += sum(f and w.endswith("y") for f,w in zip(flags[1:],row))
            if not line.ways(len(row),sum(flags)):
                continue
            obs,dist = exact(row,flags,rule)
            units[s][l,i] = obs,dist
            change += len(dist)>1
            free += 1
        if not units[s]:
            units[s][p] = 0,Counter({0:1})
    r = line.lone.result(units)
    return [count,prev,free,change,*r[4:7],*r[-2:]]


def rows():
    sheets,_ = line.marked.groups.prev.omit.fake.aside.setup()
    ref = {(r["source"],r["spaces"],r["rule"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-gaps-line.tsv")
           if r["use"]=="All"}
    for name,space,kind,pages,pair in line.readings(sheets):
        for marks in ("Q","Pair"):
            for rule in ("Free","Ends","Start","Before"):
                r = measure(sheets,pages,pair if marks=="Pair" else (),rule)
                if marks=="Pair" and rule=="Free":
                    assert r[-2:]==[float(ref[name,space,kind][k]) for k in ("hits","wins")]
                yield [name,space,kind,marks,rule,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-after-y.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule marks keep places after possible change total high mean hits wins".split())
        wr.writerows(data)
    for r in data:
        if r[1]=="Closed" and (r[0]=="ZL" or r[4]=="Before"):
            print(*r)
