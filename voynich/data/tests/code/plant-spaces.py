"""Compare drawing gaps with ordinary breaks in the same pair of lines."""
from collections import defaultdict
import csv
import importlib
import itertools

import grid
import numpy as np

direction = importlib.import_module("plant-direction")


def measure(readable):
    def spaces(a,b):
        return [(x,y) for piece in (a[:-1],b[1:]) for x,y in zip(piece,piece[1:])
                if x in readable and y in readable]
    def compare(raw,blocks,where,words):
        store = defaultdict(lambda:np.zeros(4))
        n = 0
        for s,a,b,c,d in blocks:
            u,v = spaces(a,b),spaces(c,d)
            if not u or not v:
                continue
            n += 1
            def hit(i,j):
                return int(bool(where.get((words[i],words[j]),set())-{s}))
            def values(x,y):
                return [hit(x[0],x[1])+hit(y[0],y[1]),hit(x[0],y[1])+hit(y[0],x[1])]
            actual = values((a[-1],b[0]),(c[-1],d[0]))
            imagined = np.mean([values(x,y) for x,y in itertools.product(u,v)],axis=0)
            store[s] += np.array([*actual,*imagined])
        mat = np.stack(list(store.values()))
        gap = mat[:,0]-mat[:,1]
        plain = mat[:,2]-mat[:,3]
        return [*raw[:2],n,len(store),*mat[:,:2].sum(0).astype(int),
                *mat[:,2:].sum(0).round(6),sum(gap>0),sum(gap<0),
                sum(plain>1e-9),sum(plain< -1e-9)]
    return compare


if __name__=="__main__":
    t,w,_ = direction.ends.visitor.context()
    data = list(direction.rows(measure(set(w))))
    with (grid.ROOT/"meaning/plant-spaces.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed blocks sheets gap swapped plain mixed plus minus more less".split())
        wr.writerows(data)
    print(data[0])
    for name in dict.fromkeys(r[0] for r in data):
        x = np.array([r[4:] for r in data if r[0]==name])
        print(name,x.mean(0).round(3),sum(x[:,0]>x[:,1]),sum(x[:,2]>x[:,3]))
