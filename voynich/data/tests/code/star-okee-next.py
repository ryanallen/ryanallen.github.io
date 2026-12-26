"""Test the nearest typed letters and whole neighbors on another sheet."""
from collections import Counter,defaultdict
import csv
import importlib
from math import log2
from random import Random

import grid

made = importlib.import_module("star-bath-fake")
fields = ["left","right","before","after"]


def eligible(w):
    if w.startswith("qo") or "ee" not in w:
        return None
    i = w.index("ee")+2
    if w[i:] in ("dy","y"):
        return w[:i],int(w[i:]=="dy")
    return None


def mask(w):
    hit = eligible(w)
    return hit[0]+"y" if hit else w


def places(pages,sheets):
    for page,parts in pages.items():
        for line in parts:
            for a,b,c in zip(line,line[1:],line[2:]):
                hit = eligible(b)
                if hit:
                    yield (sheets[page],*hit,a[-1],c[0],mask(a),mask(c),int(b in (a,c)))


def gain(events,values,j):
    allhits = defaultdict(Counter)
    counts = defaultdict(Counter)
    for row,y in zip(events,values,strict=True):
        s = row[0]
        for key in (s,s[0]):
            for x in ("",row[j]):
                counts[key][x] += 1
                allhits[key][x] += y
    result = 0.
    for s in sorted(k for k in counts if len(k)>1):
        group = s[0]
        p = (allhits[group][""]-allhits[s][""]+.5)/(counts[group][""]-counts[s][""]+1)
        for x,n in counts[s].items():
            if not x:
                continue
            size = counts[group][x]-n
            if size:
                a = allhits[s][x]
                q = (allhits[group][x]-a+20*p)/(size+20)
                result += a*log2(q/p)+(n-a)*log2((1-q)/(1-p))
    return round(result/len(events),9)


def score(events,values):
    scores = [gain(events,values,j) for j in range(3,7)]
    return [len(events),sum(values),*scores,max(scores)]


def rows():
    rng = Random(762)
    trial,sheets,bath = made.context()
    for r in grid.read_tsv(grid.ROOT/"meaning/star-bath-fake.tsv"):
        rule,seed = r["rule"],int(r["seed"])
        if rule=="Both":
            continue
        pages = trial(seed,rule)
        assert list(map(str,made.report(pages,sheets,bath)))==list(r.values())[2:]
        events = list(places(pages,sheets))
        outcomes = [row[2] for row in events]
        repeats = sum(r[-1] for r in events)
        groups = defaultdict(list)
        for i,r in enumerate(events):
            groups[r[:2]].append(i)
        varied = [g for g in groups.values() if len({outcomes[i] for i in g})==2]
        movable = sum(map(len,varied))
        yield [rule,seed,repeats,movable,*score(events,outcomes)]
        if not seed:
            for it in range(1,1000):
                y = outcomes.copy()
                for g in varied:
                    perm = [outcomes[i] for i in g]
                    rng.shuffle(perm)
                    for i,v in zip(g,perm,strict=True):
                        y[i] = v
                assert sum(y)==sum(outcomes)
                yield ["Mixed",it,-1,movable,*score(events,y)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-next.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow(["rule","seed","repeats","movable","words","longer",*fields,"best"])
        wr.writerows(data)
    print(len(data),data[0])
    for kind in ("Mixed","Usual"):
        sub = [r for r in data if r[0]==kind]
        print(kind,len(sub),[sum(r[i]>=data[0][i] for r in sub) for i in range(6,11)],
              [max(r[i] for r in sub) for i in range(6,11)])
