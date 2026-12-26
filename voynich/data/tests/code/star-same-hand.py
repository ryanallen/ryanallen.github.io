"""Keep one handwriting and compare plants with baths on different sheets."""
from collections import defaultdict
import csv
import importlib
from itertools import combinations,groupby

import grid

split = importlib.import_module("star-sheet-split")
sites = split.prior.once.sites


def sample():
    t,w,_ = sites.other.around.warm.long.layout()
    gaps = sites.other.around.check.marks(t,w)
    groups = defaultdict(set)
    sheets = {}
    names = []
    for (p,s,lang,h,k),ls in zip(t["pages"],t["lines"],strict=True):
        if lang=="B":
            groups[h,k].add(s)
            sheets[p] = s
            names.extend(line for _,_,_,_,line in ls if (p,line) not in gaps)
    source,spaces,words = next(sites.readings.copies(set(names)))
    assert (source,spaces)==("ZL","Closed")
    pages = {p:[] for p in sheets}
    for line in names:
        for keep,g in groupby(words.get(line,[]),key=str.isalpha):
            if keep:
                a = list(g)
                if len(a)>=3:
                    pages[line.split(".")[0]].append(a)
    return t,groups,sheets,pages


def rows():
    t,groups,sheets,pages = sample()
    def pool(group):
        return split.prior.choices({p:pages[p] for p in group},None,sheets)
    for (hand,kind),names in sorted(groups.items()):
        members = [p for p,_,lang,h,k in t["pages"] if lang=="B" and (h,k)==(hand,kind)]
        words = pool(members)
        yield ["Pages",hand,kind," ".join(sorted(names)),len(members),sum(map(sum,words.values())),
               sum(v[0] for v in words.values()),"-",0,0,0,0,0,0]
    pairs = [(a,b) for a,b in combinations(sorted(groups),2)
             if (a[0]==b[0] or a[1]==b[1]) and min(len(groups[a]),len(groups[b]))>=2
             and not groups[a]&groups[b]]
    assert pairs==[(("2","biological"),("2","herbal"))]
    a,b = pairs[0]
    left,right = map(frozenset,(groups[a],groups[b]))
    allnames = left|right
    pages2 = {p for p,_,lang,h,k in t["pages"] if lang=="B" and (h,k) in (a,b)}
    def one(g):
        return pool([p for p in pages2 if sheets[p] in g])
    for omit in ("-","okee"):
        target = split.compare(one(left),one(right),omit)
        for choice in combinations(sorted(allnames),len(left)):
            g = frozenset(choice)
            n,score,equal = split.compare(one(g),one(allnames-g),omit)
            yield ["Split","2","both"," ".join(choice),0,0,0,omit,int(g==left),n,
                   round(float(100*score),6),round(float(100*equal),6),
                   int(abs(score)>=abs(target[1])),int(abs(equal)>=abs(target[2]))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-same-hand.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("test hand kind sheets pages words longer omit book common weighted equal tail other".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[0]=="Pages":
            print(*r[:7])
        elif r[8]:
            sub = [s for s in data if s[0]=="Split" and s[7]==r[7]]
            print(*r[7:12],sum(s[-2] for s in sub),sum(s[-1] for s in sub),len(sub))
