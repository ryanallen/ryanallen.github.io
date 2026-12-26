"""Repeat the two-line test on working plant pages by the remaining hands."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

direction = importlib.import_module("plant-direction")
ends = direction.ends


def rows():
    orig,w,_ = ends.warm.long.layout()
    take = [i for h in ("1","2","3","5") for i,p in enumerate(orig["pages"]) if p[3:5]==[h,"herbal"]]
    assert len(take)==110
    t = dict(orig,pages=[orig["pages"][i] for i in take],lines=[orig["lines"][i] for i in take])
    ar = ends.visitor.around
    t = ar.layouts(t,ar.check.marks(t,w),0)
    hands = {p[0]:p[3] for p in t["pages"][2:]}
    w = {k:v for k,v in w.items() if k[0] in hands}
    _,blocks,edges = direction.layouts(t,w)
    assert sum(hands[a[0][0]]=="1" for _,a,b,c,d in blocks)==95

    def trial(seed):
        values = ends.warm.generate(dict(t,on=False),seed,"List",w,direction.code) if seed else w
        where = defaultdict(set)
        refs = defaultdict(int)
        for s,x,y in edges:
            for h in (hands[x[0]],"All"):
                where[h,values[x],values[y]].add(s)
                refs[h] += 1
        for h in ("1","2","3","5"):
            for ref in ("All",h):
                count = np.zeros(6,dtype=int)
                sheets = set()
                n = 0
                for s,a,b,c,d in blocks:
                    if h!=hands[a[0][0]]:
                        continue
                    def hit(x,y):
                        return int(bool(where.get((ref,values[x[-1]],values[y[0]]),set())-{s}))
                    count += [hit(a,b),hit(c,d),hit(a,d),hit(c,b),hit(a,c),hit(b,d)]
                    n += 1
                    sheets.add(s)
                yield ["Book" if not seed else "Fake",seed,h,ref,list(hands.values()).count(h),
                       len(sheets),n,refs[ref],*count]
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(lambda seed:list(trial(seed)),[0]+[640000+i*100 for i in range(6)]):
            yield from batch


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-hands-way.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed hand ref pages sheets blocks edges top bottom lower upper left right".split())
        wr.writerows(data)
    for i,row in enumerate(data[:8]):
        x = np.array([r[8:] for r in data[i::8]]).reshape(-1,3,2).sum(2)
        print(row[2:8],x[0],x[1:].mean(0).round(2))
