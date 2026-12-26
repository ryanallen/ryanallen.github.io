"""How often can equal-sized words trade places at the edge of a picture?"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from math import comb

import grid
import numpy as np

side = importlib.import_module("plant-sides")
around = side.around


def chances(n,a,k):
    return np.array([comb(a,h)*comb(n-a,k-h)/comb(n,k) for h in range(min(k,a)+1)])


def compare(words,seed,keys,where,unit):
    groups = defaultdict(list)
    signs = set()
    for key,at in zip(keys,where,strict=True):
        if at>1:
            continue
        word = words[key]
        first,n = around.warm.long.unused.shape(word)
        if n>2:
            continue
        x = first if word in {first,first+"y"} else ""
        if x:
            signs.add(x)
        group = key[1] if unit=="Line" else key[0]
        groups[group,n].append((x,int(at)))
    for x in sorted(signs|set("srd")):
        poly = np.array([1.])
        found,eligible,before,total = 0,0,0,0
        for entries in groups.values():
            hits = [v for z,v in entries if z==x]
            if not hits:
                continue
            n,a = len(entries),len(hits)
            k = sum(v for z,v in entries)
            at = sum(hits)
            total += a
            before += at
            if k and k<n:
                eligible += at
            if at and n-k>a-at:
                found += at
            if k:
                poly = np.convolve(poly,chances(n,a,k))
        assert np.isclose(poly.sum(),1)
        yield [seed,unit,x,total,before,eligible,found,poly@np.arange(len(poly)),poly[before:].sum()]


def rows():
    t,w,_ = around.tiny.context()
    real,keys,marks,_ = side.setup(t,w)

    def one(seed):
        words = around.warm.generate(real,seed,"",w,around.tiny.size.node) if seed else w
        return [r for unit in ["Line","Page"] for r in compare(words,seed,keys,marks[0],unit)]

    yield from one(0)
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(one,range(590000,590012)):
            yield from batch


if __name__ == "__main__":
    assert np.allclose(chances(4,2,2),[1/6,4/6,1/6])
    data = list(rows())
    with (grid.ROOT/"meaning/plant-trades.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed unit sign total before trade change mean tail".split())
        for row in data:
            line = [round(float(v),9) if isinstance(v,float) else v for v in row]
            wr.writerow(line)
            if not row[0] and row[3]>=5:
                print(*line)
    for unit in ["Line","Page"]:
        for x in "srd":
            a = np.array([row[3:] for row in data if row[0] and row[1:3]==[unit,x]])
            print(unit,x,a.mean(0).round(4),a[:,-1].min())
