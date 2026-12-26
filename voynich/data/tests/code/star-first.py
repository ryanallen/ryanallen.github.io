"""Choose with the first available page and score only the other pages."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import combinations
from math import comb,prod
from statistics import mean

import grid

even = importlib.import_module("star-even")


def pairs(pages):
    missing = defaultdict(dict)
    for p,words in pages.items():
        n = len(words)
        assert n>=200
        allways = comb(n,200)
        cache = {}
        for word,k in Counter(words).items():
            if k not in cache:
                cache[k] = comb(n-k,200)/allways
            missing[word][p] = cache[k]
    counts = Counter()
    for by in missing.values():
        for p,q in combinations(sorted(by),2):
            counts[p,q] += (1-by[p])*(1-by[q])*prod(v for k,v in by.items() if k!=p and k!=q)
    return counts


def measure(pages,sheets):
    groups = {s:sorted(p for p in sheets if sheets[p]==s) for s in sorted(set(sheets.values()))}
    assert all(len(p)==5 for p in sheets)
    variety = {p:even.draw.match.expected(Counter(words),200) for p,words in pages.items()}
    starts = {s:variety[a[0]] for s,a in groups.items()}
    best = max(starts,key=starts.get)
    rest = {p:pages[p] for a in groups.values() for p in a[1:]}
    assert len(rest)==10
    score = pairs(rest)
    later = {s:mean(variety[p] for p in a[1:]) for s,a in groups.items()}
    shares = {s:mean(score[e] for e in combinations(a[1:],2)) for s,a in groups.items()}
    out = [best,round(starts[best],7)]
    for vals in [later,shares]:
        diff = vals[best]-mean(v for s,v in vals.items() if s!=best)
        out.extend([max(vals,key=vals.get),round(vals[best],7),round(diff,7)])
    return out


def rows():
    fake = even.draw.match.fake
    sheets,_,trial = fake.context()
    print({s:sorted(p for p in sheets if sheets[p]==s) for s in sorted(set(sheets.values()))})
    def words(pages):
        return {p:[w for _,_,a in pages[p] for w in a] for p in sorted(sheets)}
    for name,space,pages,_,_ in fake.sites.sources():
        yield [name,space,0,*measure(words(pages),sheets)]
    real = words(trial(("Book",0)))
    for seed in range(686000,686099):
        yield ["Mixed","Closed",seed,*measure(even.mix(real,seed),sheets)]
    def run(job):
        return [job[0],"Closed",job[1],*measure(words(trial(job)),sheets)]
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,[(mode,684000+100*j) for j in range(32) for mode in ("Shared","Separate")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-first.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed chosen start rich later gap common shared lead".split())
        wr.writerows(data)
    for r in data[:6]:
        print(*r)
    for name in ["Mixed","Shared","Separate"]:
        subset = [r for r in data if r[0]==name]
        print(name,len(subset),[sum(r[i]==r[3] for r in subset) for i in (5,8)],
              sum(r[5]==r[3]==r[8] for r in subset),
              [sum(r[i]>=data[0][i] for r in subset) for i in (7,10)],
              sum(r[7]>=data[0][7] and r[10]>=data[0][10] for r in subset))
