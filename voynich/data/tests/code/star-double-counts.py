"""Keep the number of doubles for each marked spelling on a line, page or set."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import combinations

import grid

check = importlib.import_module("star-same-doubles")
line = check.line


def distribution(row,pair,rule):
    def key(j):
        if rule=="Free":
            return 0
        return (j==0,row[j].endswith("y"),j>0 and row[j-1].endswith("y"))
    def doubles(slots):
        return sum(j+1 in slots for j in slots)
    original = tuple(doubles({j for j,w in enumerate(row) if w==word}) for word in pair)
    options = []
    for word in pair:
        slots = {j for j,w in enumerate(row) if w==word}
        needs = Counter(map(key,slots))
        candidates = [j for j in range(len(row)) if key(j) in needs]
        options.append([(frozenset(c),doubles(c)) for c in combinations(candidates,len(slots))
                        if Counter(map(key,c))==needs])
    ways = Counter()
    def visit(used,k):
        if len(k)==len(pair):
            hit = line.lone.score([i in used for i in range(len(row))])
            ways[k+(hit,)] += 1
        else:
            for positions,d in options[len(k)]:
                if used.isdisjoint(positions):
                    visit(used|positions,k+(d,))
    visit(frozenset(),())
    hit = line.lone.score([w in pair for w in row])
    assert ways[original+(hit,)]>0
    return original,hit,ways


def add(a,b):
    return tuple(i+j for i,j in zip(a,b,strict=True))


def unit(items,n):
    target = (0,)*n
    for obs,_,_ in items:
        target = add(target,obs)
    dist = Counter({(0,)*(n+1):1})
    for _,_,ways in items:
        nxt = Counter()
        for a,count in dist.items():
            for b,k in ways.items():
                x = add(a,b)
                if all(i<=j for i,j in zip(x,target)):
                    nxt[x] += count*k
        dist = nxt
    return sum(v for _,v,_ in items),Counter({k[-1]:v for k,v in dist.items() if k[:-1]==target})


def measure(pages,sheets,pair,rule):
    bins = {mode:defaultdict(list) for mode in ("Line","Page","Set")}
    totals = (0,)*len(pair)
    for p in sorted(sheets):
        for l,i,row in pages[p]:
            if sum(w in pair for w in row)<2:
                continue
            data = distribution(row,pair,rule)
            totals = add(totals,data[0])
            for mode,key in [("Line",(l,i)),("Page",p),("Set","All")]:
                bins[mode][key].append(data)
    for mode,groups in bins.items():
        obs,counts = line.lone.combine([unit(v,len(pair)) for v in groups.values()])
        denom = sum(counts.values())
        avg = sum(k*v for k,v in counts.items())/denom
        tail = sum(v for k,v in counts.items() if k>=obs)/denom
        yield [mode," ".join(map(str,totals)),obs,min(counts),max(counts),round(avg,7),round(100*tail,8)]


def rows():
    sheets,_ = line.marked.groups.prev.omit.fake.aside.setup()
    ref = {(r["source"],r["spaces"],r["rule"],r["keep"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-same-doubles.tsv")}
    for name,space,kind,pages,pair in line.readings(sheets):
        for rule in ("Free","Before"):
            key = name,space,kind,rule
            for r in measure(pages,sheets,pair,rule):
                if r[0]=="Line":
                    assert r[-1]==float(ref[key]["hits"])
                yield [*key,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-double-counts.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule keep group doubles total low high mean hits".split())
        wr.writerows(data)
    for r in data:
        if r[1]=="Closed":
            print(*r)
