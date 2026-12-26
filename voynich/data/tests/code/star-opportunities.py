"""Count opportunities to distinguish orders on each folded sheet."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import groupby
import random

import grid

omit = importlib.import_module("star-omit")
a,b = omit.exact.a,omit.exact.b


def design(pages,sheets,rule):
    bins = defaultdict(list)
    slots = []
    for p in sorted(sheets):
        for l,i,words in pages[p]:
            parts = [list(g) for yes,g in groupby(words,key=lambda w:w in (a,b)) if yes]
            if not parts:
                continue
            keys = []
            for r in parts:
                for g in ([r] if rule=="Runs" else [[w] for w in r]):
                    k = p,len(g)
                    keys.append((bins[k],len(bins[k])))
                    bins[k].append(g.count(a))
            if max(map(len,parts))<2:
                continue
            n = sum(map(len,parts))
            lookup = [False]*(n+1)
            for j in range(n+1):
                pool = [a]*j+[b]*(n-j)
                copy = []
                for r in parts:
                    copy.append(pool[:len(r)])
                    del pool[:len(r)]
                lookup[j] = len({s[2] for s in omit.exact.outcomes(copy)})>1
            if any(lookup):
                slots.append((sheets[p],lookup,keys))
    def score():
        hits = Counter(sheet for sheet,lookup,keys in slots if lookup[sum(v[i] for v,i in keys)])
        return sum(hits.values()),max(hits.values(),default=0),hits
    return bins,slots,score


def rows(n=4999):
    sheets,_ = omit.fake.aside.setup()
    for name,spaces,pages,_,_ in omit.fake.sites.sources():
        ref = Counter(sheets[p] for p,_,_,_,counts in omit.variable(pages,sheets) if len(counts)>1)
        for rule in ("Words","Runs"):
            bins,slots,score = design(pages,sheets,rule)
            total,high,by = score()
            assert by==ref and total
            rng = random.Random(720000)
            results = []
            for _ in range(n):
                for v in bins.values():
                    rng.shuffle(v)
                t,h,_ = score()
                results.append((t,h))
            def reaches(t,h):
                return h*total>=high*t
            layout = Counter(s for s,_,_ in slots)
            for sheet in sorted(set(sheets.values())):
                yield [name,spaces,rule,sheet,layout[sheet],by[sheet],total,high,n,
                       sum(h>=high for t,h in results),sum(t>=9 for t,h in results),
                       sum(t>=9 and reaches(t,h) for t,h in results),
                       sum(t==total for t,h in results),sum(t==total and reaches(t,h) for t,h in results)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-opportunities.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule sheet possible actual total high trials hits nine share equal same".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[3]=="T6" or r[:2]==["ZL","Closed"]:
            print(*r)
