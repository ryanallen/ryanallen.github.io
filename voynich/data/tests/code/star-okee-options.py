"""Keep all three numbered signs optional in an exact word count."""
from collections import Counter
import csv
import importlib
from itertools import product

import grid

prior = importlib.import_module("star-okee-neighbors")


def allowed(first,middle,end):
    front = ("o","@221") if first else ("o",)
    back = ("y","@222") if end else ("y",)
    letters = ("d","@152") if middle else ("d",)
    return [{a+"kee"+c+b for a,b,c in product(front,back,part)} for part in (letters,("",))]


def rows():
    names,c = prior.sample()
    sheets = sorted(set(names.values()))
    left = {k for k in sheets if k.startswith("M")}
    def wins(group):
        return prior.rank.wins({k:{"okee":v} for k,v in group.items()},"okee",left)
    for source,lines in c.items():
        words = {s:Counter(w for l,k in names.items() if k==s for w in lines.get(l,[])) for s in sheets}
        for flags in (product((0,1),repeat=3) if source=="RF" else [(0,0,0)]):
            dy,y = allowed(*flags)
            assert dy.isdisjoint(y)
            counts = {s:tuple(sum(words[s][w] for w in g) for g in (dy,y)) for s in sheets}
            observed = wins(counts)
            if not any(flags):
                assert observed==(12 if source=="RF" else 16)
            size = min(map(sum,counts.values()))
            for s,(a,b) in counts.items():
                tests = []
                if a+b==size:
                    if a:
                        tests.append(wins({**counts,s:(a-1,b+1)}))
                    if b:
                        tests.append(wins({**counts,s:(a+1,b-1)}))
                yield [source,*flags,s,a,b,observed,int(bool(tests)),min(tests,default=-1),max(tests,default=-1)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-options.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source first middle end sheet dy y wins small low high".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[8]:
            print(*r)
