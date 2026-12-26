"""Hold the number of each shared beginning on baths and stars fixed."""
from collections import Counter
import csv
import importlib
from math import comb
from statistics import mean

import grid

once = importlib.import_module("star-ee-once")


def choices(pages,skip,sheets):
    counts = Counter()
    for p,parts in pages.items():
        if sheets[p]==skip:
            continue
        for a in parts:
            for w in a:
                if w.startswith("qo") or "ee" not in w:
                    continue
                i = w.index("ee")+2
                if w[i:] in ("dy","y"):
                    counts[w[:i],w[i:]] += 1
    return {x:(counts[x,"dy"],counts[x,"y"]) for x,_ in counts}


def compare(bath,star,drop):
    keys = sorted((bath.keys()&star.keys())-{drop})
    dist = Counter({0:1})
    total = long = others = second = 0
    gaps = []
    for x in keys:
        n,m = sum(bath[x]),sum(star[x])
        k = bath[x][0]+star[x][0]
        total += n
        long += bath[x][0]
        others += m
        second += star[x][0]
        gaps.append(bath[x][0]/n-star[x][0]/m)
        ways = {j:comb(n,j)*comb(m,k-j) for j in range(max(0,k-m),min(n,k)+1)}
        assert sum(ways.values())==comb(n+m,k)
        updated = Counter()
        for i,g in dist.items():
            for j,h in ways.items():
                updated[i+j] += g*h
        dist = updated
    size = sum(dist.values())
    avg = sum(j*v for j,v in dist.items())
    tail = sum(v for j,v in dist.items() if abs(j*size-avg)>=abs(long*size-avg))
    return [len(keys),total,long,others,second,round(avg/size,6),round(100*mean(gaps),6),
            sum(v>0 for v in gaps),sum(v<0 for v in gaps),round(100*tail/size,10)]


def rows():
    t,_,_ = once.sites.other.around.warm.long.layout()
    sheets = {p[0]:p[1] for p in t["pages"]}
    hands = {p[0]:p[3] for p in t["pages"]}
    data = {(label,source,spaces):pages for label,source,spaces,mode,pages in once.samples() if mode=="Plain"}
    for label,source,spaces in data:
        if label!="Baths":
            continue
        a,b = data[label,source,spaces],data["Stars",source,spaces]
        assert {hands[p] for p in a}=={"2"} and {hands[p] for p in b}=={"3"}
        for skip in ["-",*sorted({sheets[p] for p in a.keys()|b.keys()})]:
            bath,star = [choices(d,skip,sheets) for d in (a,b)]
            for drop in (["-",*sorted(bath.keys()&star.keys())] if skip=="-" else ["-"]):
                yield [source,spaces,skip,drop,*compare(bath,star,drop)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-bath-stems.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces sheet omit common baths first stars second mean equal more less chance".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[2:4]==["-","-"]:
            sub = [v for v in data if v[:2]==r[:2]]
            print(*r,"highest",max(sub,key=lambda s:s[-1]))
            if r[0:2]==["ZL","Closed"]:
                print([v for v in sub if v[2]=="H2"])
