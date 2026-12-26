"""Place paired one-use words by the letter rates of repeated spellings."""
import importlib
from itertools import combinations
from collections import Counter,defaultdict
from statistics import mean
import csv
import numpy as np
import grid

prior = importlib.import_module("plant-letter-sides")
letters = "acdehiklnoqrsty"


def cases():
    edge = prior.edge
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    for src,pages,other,*_ in prior.trial.prior.ranks.prior.test.size.sample():
        assert names==other
        yield src,0,pages,names
    for seed in range(808000,808800,100):
        for rule in ("Usual","Both"):
            out = edge.warm.generate(t,seed,rule,w,prior.trial.code)
            yield rule,seed,edge.words(out,labels),names


def score(pages,names):
    assert len(pages)==64 and all(len(ws)==36 for ws in pages.values())
    total = Counter(w for ws in pages.values() for w in ws)
    one = defaultdict(lambda:defaultdict(list))
    profiles = {}
    for p,ws in pages.items():
        repeated = []
        for w in ws:
            v = [int(c in w) for c in letters]
            if total[w]>1:
                repeated.append(v)
            else:
                one[p][len(w)].append(v)
        assert repeated
        profiles[p] = (np.sum(repeated,axis=0),len(repeated))
    counts = defaultdict(list)
    for p,q in combinations(pages,2):
        a,b = names[p],names[q]
        kind = "Side" if p[:-1]==q[:-1] else "Fold" if a==b else "Bundle" if a[0]==b[0] else "Far"
        u,m = profiles[p]
        v,n = profiles[q]
        d = u*n-v*m
        scores = []
        for length in sorted(one[p].keys() & one[q].keys()):
            x = np.array(one[p][length])@d
            y = np.array(one[q][length])@d
            scores.extend(np.sign(x[:,None]-y).ravel().tolist())
        if scores:
            counts[kind].append((a,b,len(scores),scores.count(0),50+50*mean(scores)))
    for k,rows in counts.items():
        gaps = [mean(r[4] for r in rows if s not in r[:2]) for s in set(names.values())]
        yield [k,sum(v==1 for v in total.values()),len(rows),sum(r[2] for r in rows),sum(r[3] for r in rows),
               *[round(x,6) for x in (mean(r[4] for r in rows),min(gaps),max(gaps))]]


def rows():
    for src,seed,pages,names in cases():
        n = Counter(names[p] for p in pages)
        for part,sl in [("Start",slice(36)),("End",slice(-36,None))]:
            subset = {p:ws[sl] for p,ws in pages.items() if n[names[p]]==4}
            for r in score(subset,names):
                yield [src,seed,part,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-home.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial part pair singles pages words ties score low high".split())
        wr.writerows(data)
    for r in data:
        if not r[1]:
            sims = [t[8] for t in data if t[1] and t[2:4]==r[2:4]]
            print(*r,round(mean(sims),4),sum(y>=r[8] for y in sims))
