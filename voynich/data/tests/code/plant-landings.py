"""Exchange first words while keeping both starts and ends in the comparison."""
from collections import defaultdict
import csv
import importlib

import grid
import numpy as np

direction = importlib.import_module("plant-direction")


def details(totals,blocks,where,words):
    counts = defaultdict(lambda:np.zeros(8,dtype=int))
    for sheet,a,b,c,d in blocks:
        def hits(x,y):
            return int(bool(where.get((words[x[-1]],words[y[0]]),set())-{sheet}))
        counts[sheet] += [hits(a,b),hits(c,d),hits(a,d),hits(c,b),
                          hits(a,c),hits(b,d),hits(b,c),hits(a,d)]
    x = np.stack(list(counts.values()))
    common = x.sum(0)
    assert np.array_equal(common[:6],totals[4:])
    row = x[:,0]+x[:,1]-x[:,2]-x[:,3]
    down = x[:,4]+x[:,5]-x[:,6]-x[:,7]
    return totals,[*totals[:2],len(counts),*common,
                   sum(row>0),sum(row<0),sum(down>0),sum(down<0)]


if __name__=="__main__":
    with (grid.ROOT/"meaning/plant-direction.tsv").open(encoding="utf8") as f:
        expected = list(csv.reader(f,delimiter="\t"))[1:]
    data = []
    for original,(raw,row) in zip(expected,direction.rows(details),strict=True):
        assert list(map(str,raw))==original
        data.append(row)
    with (grid.ROOT/"meaning/plant-landings.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed sheets top bottom lower upper left right otherleft otherright rowwin rowloss downwin downloss".split())
        wr.writerows(data)
    print(data[0])
    for name in dict.fromkeys(r[0] for r in data):
        x = np.array([r[3:] for r in data if r[0]==name])
        print(name,x.mean(0).round(2),sum(x[:,8]>x[:,9]),sum(x[:,10]>x[:,11]))
