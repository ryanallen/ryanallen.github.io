"""Compare nearby line ends on either side of little words before drawings."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

ends = importlib.import_module("plant-ends")


def score(t,words,seed,label,borrow):
    line = {(p[0],l):j for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
            for j,(_,_,_,_,l) in enumerate(ls)}
    events = defaultdict(list)
    last = defaultdict(dict)
    short = lambda v: ends.warm.long.unused.shape(v)[1]<=2
    for p,g,k in ends.places(t,words):
        j = line[k[:2]]
        if g==2:
            last[p][j] = words[k]
        if g==1 and short(words[k]):
            events[p].append((j,words[k]))
    rng = np.random.default_rng(610000+seed)
    reps = 999
    matches = np.zeros((2,2,reps+1),dtype=int)
    totals = np.zeros((2,4),dtype=int)
    for p,places in events.items():
        if not last[p]:
            for j,v in places:
                totals[0,0] += 1
                totals[1,0] += int(v in ("sy","dy"))
            continue
        slots = np.array(list(last[p]))
        values = np.array(list(last[p].values()),dtype=object)
        mixed = np.vstack([values,values[rng.random((reps,len(slots))).argsort(axis=1)]])
        for j,v in places:
            candidate = next((last[p][i] for i in range(j-1,j-4,-1)
                              if i in last[p] and short(last[p][i])),None)
            u = candidate if borrow and candidate else v
            ok = (mixed==u)
            for b in ([0,1] if u in ("sy","dy") else [0]):
                totals[b] += [1,int(candidate is not None),int(u!=v),int(any(ok[0,slots!=j]))]
                for d,dist in enumerate((j-slots,slots-j)):
                    matches[b,d] += ok[:,(dist>=1)&(dist<=3)].any(axis=1)
    for b,name in enumerate(("All","Pair")):
        x,y = matches[b]
        diff = x-y
        yield [label,seed,name,*totals[b],x[0],y[0],diff[0],x[1:].mean(),y[1:].mean(),
               sum(x[1:]>=x[0]),sum(diff[1:]>=diff[0])]


def rows():
    t,w,_ = ends.visitor.context()
    yield from score(t,w,0,"Book",False)
    def trial(seed):
        words = ends.warm.generate(dict(t,on=False),seed,"Little",w,ends.code)
        return list(score(t,words,seed,"Fake",False))+list(score(t,words,seed,"Borrow",True))
    with ThreadPoolExecutor(3) as pool:
        for data in pool.map(trial,[607000+i*100 for i in range(12)]):
            yield from data


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-above.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("text seed group n can changed page earlier later lead above below hits high".split())
        wr.writerows(data)
    print(data[:2])
    for j in range(4):
        x = np.array([r[3:] for r in data[2+j::4]])
        print(data[2+j][0:3],x.mean(0).round(4),x[:,6],sum(x[:,-1]<50))
