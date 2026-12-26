"""Give an ordinary place and a drawing one chance each in the same pair of lines."""
from collections import defaultdict
import csv
import importlib
import itertools

import grid
import numpy as np

direction = importlib.import_module("plant-direction")
spaces = importlib.import_module("plant-spaces")


def measure(readable):
    original = spaces.measure(readable)
    def compare(raw,blocks,where,words):
        rng = np.random.default_rng(639000+raw[1])
        def cuts(a,b):
            return [(x,y) for piece in (a[:-1],b[1:]) for x,y in zip(piece,piece[1:])
                    if x in readable and y in readable]
        samples = defaultdict(lambda:np.zeros(999,dtype=int))
        exact = defaultdict(float)
        plant = defaultdict(int)
        n = 0
        for s,a,b,c,d in blocks:
            u,v = cuts(a,b),cuts(c,d)
            if not u or not v:
                continue
            n += 1
            def hit(i,j):
                return int(bool(where.get((words[i],words[j]),set())-{s}))
            def lead(x,y):
                return hit(*x)+hit(*y)-hit(x[0],y[1])-hit(y[0],x[1])
            plant[s] += lead((a[-1],b[0]),(c[-1],d[0]))
            choices = [lead(x,y) for x,y in itertools.product(u,v)]
            samples[s] += rng.choice(choices,999)
            exact[s] += np.mean(choices)
        assert n==91
        diff = np.array([exact[s]-plant[s] for s in plant])
        check = original(raw,blocks,where,words)
        assert abs(sum(diff)-(check[6]-check[7]-check[4]+check[5]))<.000002
        made = np.array(list(plant.values()))
        rows = np.stack(list(samples.values()))
        better,worse = (rows>0).sum(0),(rows<0).sum(0)
        a,b = sum(made>0),sum(made<0)
        score = rows.sum(0)
        return [*raw[:2],sum(made),a,b,len(made)-a-b,
                *np.round([score.mean(),better.mean(),worse.mean(),len(made)-better.mean()-worse.mean()],5),
                sum(score<=sum(made)),sum(better-worse<=a-b),sum(diff>1e-9),sum(diff< -1e-9)]
    return compare


if __name__=="__main__":
    t,w,_ = direction.ends.visitor.context()
    data = list(direction.rows(measure(set(w))))
    with (grid.ROOT/"meaning/plant-single-space.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed lead wins losses ties plain more less same low small above below".split())
        wr.writerows(data)
    print(data[0])
    for name in dict.fromkeys(r[0] for r in data):
        x = np.array([r[2:] for r in data if r[0]==name])
        print(name,x.mean(0).round(2))
