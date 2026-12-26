"""Compare straight and switched lines with and without the same boundary signs."""
from collections import defaultdict
import csv
import importlib
import itertools

import grid
import numpy as np

direction = importlib.import_module("plant-direction")


def measure(readable):
    def cuts(a,b):
        return [(x,y) for piece in (a[:-1],b[1:]) for x,y in zip(piece,piece[1:])
                if x in readable and y in readable]
    def compare(raw,blocks,where,words):
        signs = grid.eva_signs if raw[0] in ("Book","Fake") else list
        totals = [defaultdict(list),defaultdict(list)]
        for s,a,b,c,d in blocks:
            split = [[],[]]
            def hit(x,y):
                return int(bool(where.get((x,y),set())-{s}))
            for (a0,a1),(b0,b1) in itertools.product(cuts(a,b),cuts(c,d)):
                i,j,k,l = (words[z] for z in (a0,a1,b0,b1))
                if i==k or j==l:
                    continue
                same = signs(i)[-1]==signs(k)[-1] or signs(j)[0]==signs(l)[0]
                split[int(same)].append([hit(i,j)+hit(k,l),hit(i,l)+hit(k,j)])
            for x,y in zip(totals,split,strict=True):
                if y:
                    x[s].append(np.array(y))
        out = []
        for group,scores in zip(("Changed","Kept"),totals,strict=True):
            items = [a for items in scores.values() for a in items]
            means = np.array([sum((a.mean(0) for a in items)) for items in scores.values()])
            u,v = means.sum(0)
            plus = sum(means[:,0]>means[:,1]+1e-9)
            minus = sum(means[:,1]>means[:,0]+1e-9)
            out.append([*raw[:2],group,len(items),len(scores),sum(map(len,items)),
                        sum(np.count_nonzero(a[:,0]!=a[:,1]) for a in items),
                        round(u,6),round(v,6),round(100*(u-v)/(2*len(items)),6),
                        plus,minus,len(scores)-plus-minus])
        return out
    return compare


if __name__=="__main__":
    t,w,_ = direction.ends.visitor.context()
    data = [row for pair in direction.rows(measure(set(w))) for row in pair]
    with (grid.ROOT/"meaning/plant-boundary.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed group blocks sheets tries differs straight mixed gain wins losses ties".split())
        wr.writerows(data)
    print(data[:2])
    for name in dict.fromkeys(r[0] for r in data):
        a,b = [np.array([r[3:] for r in data if r[0]==name and r[2]==k]) for k in ("Changed","Kept")]
        print(name,*[round(float(x[:,6].mean()),4) for x in (a,b)],sum(b[:,6]>0),sum(b[:,7]>b[:,8]))
