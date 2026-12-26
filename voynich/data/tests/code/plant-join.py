"""Compare joins at drawings with ordinary spaces and deliberately split words."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import re

import grid
import numpy as np

around = importlib.import_module("plant-around")
warm = around.warm


def signs(w):
    return re.findall(r"c[ktpf]h|[cs]h|.",w)


def check(t,words,seed):
    sheets = {p[0]:p[1] for p in t["pages"][2:]}
    occurs = defaultdict(set)
    for (p,l,i),w in words.items():
        occurs[w].add(sheets[p])
    def known(word,s):
        return int(bool(occurs.get(word,set())-{s}))

    singles = defaultdict(list)
    normal = defaultdict(list)
    drawings = []
    for (p,l,i),w in words.items():
        s = sheets[p]
        single = signs(w)
        for j in range(1,len(single)):
            a,b = "".join(single[:j]),"".join(single[j:])
            assert a+b==w
            singles[j,len(single)-j].append((s,known(a+b,s)))
    for page,lines in zip(t["pages"][2:],t["lines"][2:],strict=True):
        p=page[0]
        s=sheets[p]
        for n,_,_,g,l in lines:
            for j in range(1,n):
                a,b = words.get((p,l,j-1)),words.get((p,l,j))
                if not a or not b:
                    continue
                lens = len(signs(a)),len(signs(b))
                edges = (j==1,j==n-1)
                if j in g:
                    drawings.append((s,lens,edges,known(a+b,s),known(a,s)*known(b,s)))
                elif j-1 not in g and j+1 not in g:
                    for flag in [edges,None]:
                        normal[lens,flag].append((s,known(a+b,s)))

    for mode in ["Length","Edges"]:
        for part in ["All","Tiny"]:
            subset = [d for d in drawings if part=="All" or d[1][0]<=2]
            results = []
            for s,lens,edges,hit,pieces in subset:
                pool = [v for other,v in normal[lens,edges if mode=="Edges" else None] if other!=s]
                real = [v for other,v in singles[lens] if other!=s]
                if pool and real:
                    results.append((hit,pieces,sum(pool)/len(pool),sum(real)/len(real)))
            yield [seed,mode,part,len(subset),sum(d[3] for d in subset),len(results),
                   *np.array(results).sum(0)]


def rows():
    t,w,_ = around.tiny.context()
    real = around.layouts(t,around.check.marks(t,w),0)
    yield from check(real,w,0)
    def trial(seed):
        return list(check(real,warm.generate(real,seed,"",w,around.tiny.size.node),seed))

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,range(590000,590012)):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-join.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed match part breaks hits used joined pieces ordinary planted".split())
        for row in data:
            wr.writerow([*row[:6],int(row[6]),int(row[7]),round(row[8],6),round(row[9],6)])
    for r in data[:4]:
        print(*r)
        a = np.array([row[3:] for row in data[4:] if row[1:3]==r[1:3]])
        print(a.mean(0).round(3),a[:,1].min(),a[:,1].max())
