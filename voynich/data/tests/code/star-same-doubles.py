"""Condition on the number of identical neighbors of each marked spelling."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import combinations

import grid

previous = importlib.import_module("star-after-y")
line = previous.line


def exact(row,pair,rule):
    def doubles(places):
        return sum(j+1 in places for j in places)
    def key(j):
        if rule=="Free":
            return 0
        return (j==0,row[j].endswith("y"),j>0 and row[j-1].endswith("y"))
    need = []
    for w in pair:
        sites = {j for j,x in enumerate(row) if x==w}
        if sites:
            needs = Counter(map(key,sites))
            allowed = [j for j in range(len(row)) if key(j) in needs]
            options = [(frozenset(a),doubles(a)==doubles(sites))
                       for a in combinations(allowed,len(sites)) if Counter(map(key,a))==needs]
            need.append(options)
    counts = Counter()
    keep = Counter()
    def place(at,used,ok):
        if at==len(need):
            score = line.lone.score([j in used for j in range(len(row))])
            counts[score] += 1
            if ok:
                keep[score] += 1
            return
        for where,match in need[at]:
            if used.isdisjoint(where):
                place(at+1,used|where,ok and match)
    place(0,frozenset(),True)
    flags = [w in pair for w in row]
    obs,ref = previous.exact(row,flags,rule)
    assert counts[0]*ref[1]==counts[1]*ref[0] and keep[obs]>0
    return obs,counts,keep


def measure(sheets,pages,pair,rule):
    units = defaultdict(dict)
    n = before = after = forced = 0
    for p,s in sorted(sheets.items()):
        for l,i,row in pages[p]:
            if not line.ways(len(row),sum(w in pair for w in row)):
                continue
            obs,counts,keep = exact(row,pair,rule)
            n += 1
            before += len(counts)>1
            after += len(keep)>1
            forced += obs and len(keep)==1
            units[s][l,i] = obs,keep
        if not units[s]:
            units[s][p] = 0,Counter({0:1})
    r = line.lone.result(units)
    return [n,before,after,forced,*r[4:7],*r[-2:]]


def rows():
    sheets,_ = line.marked.groups.prev.omit.fake.aside.setup()
    for name,space,kind,pages,pair in line.readings(sheets):
        for rule in ("Free","Before"):
            yield [name,space,kind,rule,*measure(sheets,pages,pair,rule)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-same-doubles.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule keep possible before after forced total high mean hits wins".split())
        wr.writerows(data)
    for r in data:
        print(*r)
