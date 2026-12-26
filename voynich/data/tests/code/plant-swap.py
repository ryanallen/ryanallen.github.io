"""Swap words among single picture breaks while keeping their lengths."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

join = importlib.import_module("plant-join")
around = join.around


def compare(t,words,seed):
    sheets = {p[0]:p[1] for p in t["pages"][2:]}
    occurs = defaultdict(set)
    for (p,l,i),word in words.items():
        occurs[word].add(sheets[p])
    gaps = []
    for p,lines in zip(t["pages"][2:],t["lines"][2:],strict=True):
        page,s = p[:2]
        for n,ps,pe,g,l in lines:
            if len(g)!=1:
                continue
            a,b = words.get((page,l,g[0]-1)),words.get((page,l,g[0]))
            if a and b:
                gaps.append((a,b,s))
    assert len(gaps)==254
    rng = np.random.default_rng(602000+seed)
    for mode in ["Both","Moved"]:
        for side in [0,1]:
            groups = defaultdict(list)
            for a,b,s in gaps:
                lens = len(join.signs(a)),len(join.signs(b))
                groups[lens if mode=="Both" else lens[side]].append((a,b,s))
            values = np.zeros(1999,dtype=int)
            choice = change = actual = 0
            expected = 0.
            for rows in groups.values():
                n = len(rows)
                options = [r[side] for r in rows]
                if len(set(options))>1:
                    choice += n
                hit = np.array([[int(bool(occurs.get((a+v if side else v+b),set())-{s}))
                                 for v in options] for a,b,s in rows])
                actual += int(np.trace(hit))
                expected += hit.sum()/n
                change += int((hit.max(1)!=hit.min(1)).sum())
                order = np.arange(n)
                mixed = rng.permuted(np.tile(order,(len(values),1)),axis=1)
                values += hit[order,mixed].sum(axis=1)
            yield [seed,mode,"Left" if not side else "Right",len(gaps),choice,change,actual,expected,
                   min(values),max(values),sum(values<=actual)]


def rows():
    t,w,_ = around.tiny.context()
    real = around.layouts(t,around.check.marks(t,w),0)
    yield from compare(real,w,0)
    def one(seed):
        made = around.warm.generate(real,seed,"",w,around.tiny.size.node)
        return list(compare(real,made,seed))

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(one,range(590000,590012)):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-swap.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed keep move n choices change actual expected low high few".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
    for r in data[:4]:
        print(*r)
        a = [row[-1] for row in data[4:] if row[1:3]==r[1:3]]
        print(a)
