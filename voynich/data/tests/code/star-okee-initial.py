"""Count the extra longer endings just before each next initial."""
from collections import Counter,defaultdict
import csv
from fractions import Fraction
import importlib
from random import Random

import grid

echo = importlib.import_module("star-okee-echo")
align = importlib.import_module("star-okee-spans")


def cases():
    for name,seed,data in echo.samples():
        if name!="RF numbers":
            yield name,seed,"Apart",data
    keep = [m for m in align.places() if len(m)==3 and all(e[6].isalpha() for e in m.values())]
    assert len(keep)==371
    for name in ("ZL","IT","RF"):
        yield name,0,"Aligned",[r[name] for r in keep]


def test(events,rng):
    use = [r for r in events if r[6] not in ("q"+r[1]+"dy","q"+r[1]+"y")]
    groups = defaultdict(list)
    observed = Counter()
    for r in use:
        groups[r[:2]].append((r[4],r[2]))
        observed[r[4]] += r[2]
    pools = []
    expected = Counter()
    fixed = Counter()
    for g in groups.values():
        k = sum(y for _,y in g)
        keys = [x for x,_ in g]
        for x,n in Counter(keys).items():
            expected[x] += Fraction(n*k,len(g))
        if 0<k<len(g) and len(set(keys))>1:
            pools.append((keys,k))
        else:
            fixed.update(x for x,y in g if y)
    diffs = {x:observed[x]-expected[x] for x in expected}
    top = min(diffs,key=lambda x:(-abs(diffs[x]),x))
    goal = abs(diffs["q"])
    leader = abs(diffs[top])
    low = {x:int(expected[x]-goal) if expected[x]>=goal else -1 for x in expected}
    high = {x:-int(-(expected[x]+goal)//1) for x in expected}
    def unusual(x,v):
        return v[x]<=low[x] or v[x]>=high[x]
    hit = anyhit = best = 0
    for i in range(999):
        v = fixed.copy()
        for keys,k in pools:
            v.update(rng.sample(keys,k))
        hit += unusual("q",v)
        anyhit += any(unusual(x,v) for x in expected)
        best += any(abs(v[x]-expected[x])>=leader for x in expected)
    assert hit<=anyhit and best<=anyhit
    return [len(use),sum(r[4]=="q" for r in use),observed["q"],round(float(expected["q"]),8),
            round(float(diffs["q"]),8),hit,anyhit,top,round(float(diffs[top]),8),best,
            sum(len(v) for v,_ in pools)]


if __name__=="__main__":
    rng = Random(768)
    data = [[name,seed,mode,*test(events,rng)] for name,seed,mode,events in cases()]
    with (grid.ROOT/"meaning/star-okee-initial.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed mode places q longer expected extra hit any top difference best movable".split())
        wr.writerows(data)
    print(len(data))
    ref = data[0]
    for r in data:
        if r[1]==0:
            print(*r)
    print("fakes",sum(abs(r[7])>=abs(ref[7]) for r in data if r[1]),sum(abs(r[11])>=abs(ref[11]) for r in data if r[1]))
