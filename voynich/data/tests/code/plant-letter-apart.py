"""Place one-use words from one part of a page using another part."""
from collections import Counter,defaultdict
from itertools import product
from statistics import mean
import importlib
import csv
import numpy as np
import grid

home = importlib.import_module("plant-letter-home")
download = importlib.import_module("plant-y-download")
edge = home.prior.edge
letters = home.letters


def cases(starts):
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    for src,pages,other,*_ in home.prior.trial.prior.ranks.prior.test.size.sample():
        assert other==names
        yield src,0,pages,names
    for seed in starts:
        for rule,script in (("Usual",edge.made.code),("Page",download.code)):
            out = edge.warm.generate(t,seed,rule,w,script)
            yield rule,seed,edge.words(out,labels),names


def select(pages,names):
    sizes = Counter(names[p] for p in pages)
    picks = {p:ws[-36:] for p,ws in pages.items() if sizes[names[p]]==4}
    assert len(picks)==64 and all(len(ws)==36 for ws in picks.values())
    return picks


def sheets(pages,names,take,rule="All"):
    total = Counter(w for ws in pages.values() for w in ws)
    vectors = {w:np.array([int(c in w) for c in letters]) for w in total}
    grouped = defaultdict(list)
    rare,common = {},{}
    for p,ws in pages.items():
        grouped[names[p]].append(p)
        refs,targets = (ws,ws) if take==0 else (ws[:take],ws[-take:]) if take>0 else (ws[take:],ws[:-take])
        rare[p] = [w for w in targets if total[w]==1]
        kept = [vectors[w] for w in refs if total[w]>1]
        common[p] = (sum(kept),len(kept))
    for key,ps in grouped.items():
        assert [p[-1] for p in ps]==list("rvrv")
        swap = dict(zip(ps,ps[2:]+ps[:2]))
        avg = []
        for flip in [False,True]:
            scores = []
            for p,q in product(ps[:2],ps[2:]):
                a,m = common[p]
                b,n = common[q]
                if not m*n:
                    continue
                d = a*n-b*m
                pairs = [(u,v) for u in rare[swap[p] if flip else p] for v in rare[swap[q] if flip else q]
                         if len(u)==len(v) and (rule=="All" or (u[-1]==v[-1])==(rule=="Same"))]
                if pairs:
                    x = np.array([vectors[u]-vectors[v] for u,v in pairs])
                    scores.append(50+50*np.sign(x@d).mean())
            if scores:
                avg.append(mean(scores))
        if len(avg)==2:
            yield key,avg


def score(data):
    a,b = np.array(list(data.values())).T
    trials = np.array([0.])
    for u,v in zip(a,b):
        trials = np.concatenate([trials+u,trials+v])
    trials /= len(a)
    left = (a.sum()-a)/(len(a)-1)
    return [len(a),*[round(x,6) for x in (a.mean(),trials.mean(),left.min(),left.max())],
            int((a>b+1e-9).sum()),len(trials),int((trials>=a.mean()-1e-9).sum())]


def rows():
    for src,seed,pages,names in cases(range(819000,820200,100)):
        sub = select(pages,names)
        for take in (0,18,-18,15,-15):
            result = score(dict(sheets(sub,names,take)))
            yield [src,seed,abs(take),"Last" if take>0 else "First" if take<0 else "All",*result]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-apart.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial size target sheets right mixed low high wins ways matches".split())
        wr.writerows(data)
    for r in data:
        if r[1]:
            continue
        sims = [[t[5] for t in data if t[0]==k and t[2:4]==r[2:4]] for k in ("Usual","Page")]
        print(*r,*[(round(mean(v),3),sum(x>=r[5] for x in v)) for v in sims])
