"""Compare repeated neighbors by equal draws and pairs of events on separate sheets."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import combinations,groupby
import random
from statistics import mean

import grid

matched = importlib.import_module("star-same-length")
fake = matched.fake


def events(pages,sheets,seed):
    rng = random.Random(seed)
    out = []
    for p in sorted(sheets):
        lines = [a for l,i,a in pages[p]]
        items = [u for a in lines for u in a]
        if seed:
            rng.shuffle(items)
        at = 0
        for a in lines:
            for u,g in groupby(items[at:at+len(a)]):
                n = len(list(g))
                if n>1:
                    out.append((p,sheets[p],u,n-1))
            at += len(a)
    return out


def score(items,mode):
    a = [(p,s,w) for p,s,w,n in items for _ in range(n if mode=="Pairs" else 1)]
    c = Counter(w for p,s,w in a)
    total,agree = Counter(),Counter()
    for (p,s,w),(q,t,v) in combinations(a,2):
        k = "page" if p==q else "fold" if s==t else "other"
        total[k] += 1
        agree[k] += w==v
    def rate(k):
        same,n = sum(agree.values()) if not k else agree[k],sum(total.values()) if not k else total[k]
        return round(100*same/n,6) if n else -1
    draw = round(matched.expected(c,20),6) if len(a)>=20 else -1
    return [mode,len(a),len(c),draw,rate(""),rate("page"),rate("fold"),rate("other"),
            total["other"],agree["other"]]


def rows():
    sheets,_,trial = fake.context()
    def one(name,space,seed,pages):
        a = events(pages,sheets,seed if name=="Mixed" else 0)
        return [[name,space,seed,*score(a,mode)] for mode in ("Pairs","Runs")]
    for name,space,pages,_,_ in fake.sites.sources():
        yield from one(name,space,0,pages)
    book = trial(("Book",0))
    for seed in range(704000,704099):
        yield from one("Mixed","Closed",seed,book)
    def run(seed):
        return one("Shared","Closed",seed,trial(("Shared",seed)))
    with ThreadPoolExecutor(3) as pool:
        for pair in pool.map(run,[684000+100*j for j in range(32)]):
            yield from pair


if __name__=="__main__":
    data = list(rows())
    prior = list(grid.read_tsv(grid.ROOT/"meaning/star-all-doubles.tsv"))
    check = {(r["source"],r["spaces"],int(r["seed"])):int(r["total"]) for r in prior}
    assert all(r[4]==check[tuple(r[:3])] for r in data[::2])
    with (grid.ROOT/"meaning/star-repeat-share.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed mode events types draw same page fold other pairs hits".split())
        wr.writerows(data)
    for r in data[:12]:
        print(*r)
    for j in range(2):
        for name in ["Mixed","Shared"]:
            group = [r for r in data[j::2] if r[0]==name]
            print(data[j][3],name)
            for col in (6,7,10):
                vals = [r[col] for r in group if r[col]>=0]
                print(col,len(vals),round(mean(vals),5),sum(x>=data[j][col] for x in vals))
