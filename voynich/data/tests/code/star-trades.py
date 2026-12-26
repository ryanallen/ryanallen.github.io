"""Shuffle spellings while preserving each page's variety at every word length."""
from collections import Counter,defaultdict
import csv
import importlib
import random
from statistics import mean

import grid

even = importlib.import_module("star-even")


class Trades:
    def __init__(self,pages):
        self.start = {p:Counter(words) for p,words in pages.items()}
        self.length = {w:len(even.draw.match.variety.signs(w)) for words in pages.values() for w in words}
        self.total = sum(self.start.values(),Counter())
        self.profile = self.describe(self.start)
        groups = defaultdict(list)
        for p,counts in self.start.items():
            for w,c in counts.items():
                groups[(self.length[w],c)].append((p,w))
        self.groups = list(groups.values())
        self.slots = [(j,i) for j,g in enumerate(self.groups) for i in range(len(g))]

    def describe(self,by):
        return {p:Counter((self.length[w],n) for w,n in counts.items()) for p,counts in by.items()}

    def trade(self,seed,steps):
        rng = random.Random(seed)
        by = {p:c.copy() for p,c in self.start.items()}
        groups = [g.copy() for g in self.groups]
        for _ in range(steps*len(self.slots)):
            j,i = rng.choice(self.slots)
            group = groups[j]
            k = rng.randrange(len(group))
            p,a = group[i]
            q,b = group[k]
            if p==q or b in by[p] or a in by[q]:
                continue
            by[p][b] = by[p].pop(a)
            by[q][a] = by[q].pop(b)
            group[i],group[k] = (p,b),(q,a)
        assert self.describe(by)==self.profile
        assert sum(by.values(),Counter())==self.total
        changed = sum(by[p][w]!=c for p,counts in self.start.items() for w,c in counts.items())
        return {p:list(counts.elements()) for p,counts in by.items()},100*changed/len(self.slots)


def score(pages,sheets):
    vals = even.scores(pages,200)
    kept = defaultdict(list)
    for g,v in vals.items():
        if len({sheets[p] for p in g})==1:
            kept[sheets[g[0]]].append(v)
    scores = {s:mean(a) for s,a in sorted(kept.items())}
    best = max(scores,key=scores.get)
    other = mean(v for s,v in scores.items() if s!=best)
    return [best,*[round(x,7) for x in (scores["T2"],scores[best],scores[best]-other,mean(scores.values()))]]


def rows():
    sheets,_,trial = even.draw.match.fake.context()
    for method,start in [("Book",0),("Shared",684000)]:
        real = trial((method,start))
        pages = {p:[w for _,_,a in real[p] for w in a] for p in sorted(sheets)}
        engine = Trades(pages)
        yield [method,0,0,0.,*score(pages,sheets)]
        for steps,n in [(10,199),(50,39)]:
            for j in range(n):
                seed = 693000+(500 if steps==50 else 0)+j
                copy,changed = engine.trade(seed,steps)
                yield [method,steps,seed,round(changed,4),*score(copy,sheets)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-trades.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source steps seed changed best t2 high lead average".split())
        wr.writerows(data)
    for name in ["Book","Shared"]:
        orig = next(r for r in data if r[0]==name)
        print(orig)
        for k in [10,50]:
            subset = [r for r in data if r[:2]==[name,k]]
            print(k,len(subset),[round(mean(r[i] for r in subset),4) for i in (3,5,6,7,8)],
                  [sum(r[i]>=orig[i] for r in subset) for i in range(5,9)],
                  sum(r[6]>=orig[6] and r[7]>=orig[7] for r in subset),Counter(r[4] for r in subset))
