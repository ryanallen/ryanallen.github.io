"""Count shared lines again after removing the most widespread pairs."""
import importlib
import random
from statistics import mean
import csv
import grid

agree = importlib.import_module("plant-star-agree")


def measure(a,b):
    shared = sorted(a.keys()&b.keys(),key=lambda p:(-len(a[p])-len(b[p]),p))
    def lines(omit):
        return sum(len({i for p in shared[omit:] for i in d[p]}) for d in (a,b))
    return [len(shared),*(lines(k) for k in (0,1,5))],shared


def pools():
    data,groups = agree.prior.readings()
    return [agree.prepare(data,ps,True)[0] for ps in groups]


def rows():
    groups = pools()
    a,b = [agree.sample(g,None) for g in groups]
    actual,shared = measure(a,b)
    for p in shared[:5]:
        print(*p,len(a[p]),len(b[p]))
    rng = random.Random(853)
    draws = [measure(*(agree.sample(g,rng) for g in groups))[0] for _ in range(1999)]
    for kind in ("All","Same"):
        sub = [r for r in draws if kind=="All" or r[0]==actual[0]]
        for j,count in enumerate((0,1,5),1):
            vals = [r[j] for r in sub]
            yield [kind,count," ".join(" ".join(p) for p in shared[:count]) or "-",
                   actual[0]-count,actual[j],round(mean(vals),4),sum(x>=actual[j] for x in vals),len(vals)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-busy.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("group omit removed pairs lines expected high tries".split())
        wr.writerows(data)
    for r in data:
        print(*r)
