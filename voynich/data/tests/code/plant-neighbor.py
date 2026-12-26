"""Hold each side of a single picture break still and replace its neighbor."""
from collections import Counter,defaultdict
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
    normal = defaultdict(list)
    gaps = []
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        page,s = p[:2]
        for n,_,_,g,l in ls:
            for j in range(1,n):
                a,b = words.get((page,l,j-1)),words.get((page,l,j))
                if not a or not b:
                    continue
                lens = len(join.signs(a)),len(join.signs(b))
                edges = (j==1,j==n-1)
                if g==[j]:
                    gaps.append((s,lens,edges,a,b))
                elif j not in g and j-1 not in g and j+1 not in g:
                    for flag in [None,edges]:
                        normal[lens,flag].append((s,a,b))
    assert len(gaps)==254
    for label in ["Length","Edges"]:
        stats = []
        for s,lens,edges,a,b in gaps:
            options = [(u,v) for q,u,v in normal[lens,edges if label=="Edges" else None] if s!=q]
            n = len(options)
            if not n:
                continue
            def hit(u,v):
                return int(bool(occurs.get(u+v,set())-{s}))
            left,right = (Counter(group) for group in zip(*options))
            keepa = sum(count*hit(a,v) for v,count in right.items())/n
            keepb = sum(count*hit(u,b) for u,count in left.items())/n
            together = sum(hit(u,v) for u,v in options)/n
            apart = sum(nu*nv*hit(u,v) for u,nu in left.items() for v,nv in right.items())/n**2
            stats.append((hit(a,b),keepa,keepb,together,apart,int(keepa>0),int(keepb>0)))
        yield [seed,label,len(stats),*map(sum,zip(*stats))]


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
    with (grid.ROOT/"meaning/plant-neighbor.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed match used hits left right ordinary apart canleft canright".split())
        for row in data:
            wr.writerow([round(v,6) if isinstance(v,float) else v for v in row])
    for row in data[:2]:
        print(*row)
        v = np.array([r[2:] for r in data[2:] if r[1]==row[1]])
        print(v.mean(0).round(4),v.min(0).round(4),v.max(0).round(4))
