"""Let each fake pick the beginning, one omitted sheet and either direction."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import combinations

import grid

equal = importlib.import_module("star-okee-equal")
made = equal.made


def best(data,group,n):
    options = []
    for skip in sorted(data):
        sheets = sorted(data.keys()-{skip})
        for x in sorted(set.intersection(*(set(data[k]) for k in sheets))):
            counts = {k:data[k][x] for k in sheets}
            if min(map(sum,counts.values()))<n or not all(any(v[j] for v in counts.values()) for j in range(2)):
                continue
            a,b = equal.measure(counts,group-{skip},n)
            options.append((max(a,b),x,skip,"Higher" if a>=b else "Lower"))
    return [len(options),*max(options,default=(-1,"-","-","-"))]


def samples():
    trial,sheets,bath = made.context()
    left = {sheets[p] for p in bath}
    check = {(r["rule"],int(r["seed"]),int(r["draw"])):(float(r["above"]),float(r["below"]))
             for r in grid.read_tsv(grid.ROOT/"meaning/star-okee-equal.tsv") if r["actual"]=="1"}
    def one(r):
        rule,seed = r["rule"],int(r["seed"])
        pages = trial(seed,rule)
        data = made.okee.counts(pages,sheets)
        for n in (3,5):
            counts = {s:v.get("okee",(0,0)) for s,v in data.items() if s!="T2"}
            assert tuple(equal.measure(counts,left,n))==check[rule,seed,n]
        return rule,seed,data,left
    with ThreadPoolExecutor(2) as pool:
        yield from pool.map(one,grid.read_tsv(grid.ROOT/"meaning/star-bath-fake.tsv"))


def rows(inputs):
    for rule,seed,data,left in inputs:
        for g in ([left] if seed else combinations(sorted(data),4)):
            for n in (5,3):
                yield [rule,seed," ".join(sorted(g)),int(set(g)==left),n,*best(data,set(g),n)]


if __name__=="__main__":
    inputs = list(samples())
    data = list(rows(inputs))
    with (grid.ROOT/"meaning/star-okee-best.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed first actual draw choices best start skip direction".split())
        wr.writerows(data)
    with (grid.ROOT/"meaning/star-okee-counts.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed sheet start dy y".split())
        for rule,seed,groups,_ in inputs:
            for s,counts in sorted(groups.items()):
                for x,(a,b) in sorted(counts.items()):
                    wr.writerow([rule,seed,s,x,a,b])
    print(len(data))
    for n in (5,3):
        book = next(r for r in data if r[0]=="Book" and r[3] and r[4]==n)
        print(book)
        for rule in ("Book","Usual","Both"):
            use = [r for r in data if r[0]==rule and r[4]==n]
            print(rule,len(use),sum(r[5]>0 for r in use),sum(r[6]>=book[6] for r in use),
                  max(r[6] for r in use))
