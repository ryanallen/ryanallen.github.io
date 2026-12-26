"""Hold qokeey positions fixed and test both neighbors of every double."""
from collections import Counter,defaultdict
import csv
import importlib
import random

import grid

sites = importlib.import_module("star-double-sites")
key = sites.word
target = "chedy"


def context(pages,mode):
    source = defaultdict(list)
    use = defaultdict(lambda:defaultdict(list))
    for p in sorted(pages):
        for line,start,a in pages[p]:
            part = p if mode=="Page" else (p,line,start)
            positions = {}
            for i,w in enumerate(a):
                if w!=key:
                    positions[i] = len(source[part])
                    source[part].append(w)
            for i,w in enumerate(a):
                if w!=key or (i and a[i-1]==key):
                    continue
                end = i+1
                while end<len(a) and a[end]==key:
                    end += 1
                assert end-i in (1,2)
                for j,label in [(i-1,"before"),(end,"after")]:
                    if j in positions:
                        use[part][end-i,label].append(positions[j])
    out = []
    for part,entries in use.items():
        indices = sorted({k for a in entries.values() for k in a})
        lookup = {k:i for i,k in enumerate(indices)}
        out.append((source[part],indices,[(label,[lookup[k] for k in ids]) for label,ids in entries.items()]))
    return out


def counts(groups,rng=None):
    seen = defaultdict(Counter)
    for pool,indices,slots in groups:
        words = rng.sample(pool,len(indices)) if rng else [pool[k] for k in indices]
        for label,ids in slots:
            for k in ids:
                seen[label][words[k]] += 1
    x,y,z = seen[2,"before"],seen[2,"after"],seen[1,"before"]
    n,m,l = sum(x.values()),sum(y.values()),sum(z.values())
    peak = max(max(x.values()),max(y.values()))
    gap = x[target]/n-z[target]/l
    return [n,x[target],m,y[target],l,z[target],peak,round(100*gap,7)]


def rows():
    for name,space,pages,_,_ in sites.sources():
        assert len(pages)==16
        for mode in ("Line","Page"):
            groups = context(pages,mode)
            observed = counts(groups)
            rng = random.Random(700000)
            runs = 1999
            mixed = [counts(groups,rng) for _ in range(runs)]
            assert all(r[:6:2]==observed[:6:2] for r in mixed)
            hits = [sum(r[k]>=observed[k] for r in mixed) for k in (1,6,7)]
            anyword = sum(r[6]>=observed[1] for r in mixed)
            yield [name,space,mode,*observed,runs,*hits,anyword]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-before.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces mode before first after last alone prior high gap runs direct peak diff any".split())
        wr.writerows(data)
    for r in data:
        print(*r)
