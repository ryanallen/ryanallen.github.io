"""Does joining dy or sy to its left neighbor give a spelling on a different sheet?"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

ends = importlib.import_module("plant-ends")
signs = importlib.import_module("plant-join").signs


def score(t,words,seed):
    sheets = {p[0]:p[1] for p in t["pages"][2:]}
    seen = defaultdict(set)
    for (p,_,_),v in words.items():
        seen[v].add(sheets[p])
    def known(v,s):
        return int(bool(seen.get(v,set())-{s}))

    pieces = defaultdict(list)
    pool = defaultdict(list)
    for (p,l,i),v in words.items():
        suffix = v[-2:]
        if suffix in ("sy","dy") and len(v)>2:
            s = sheets[p]
            left = v[:-2]
            assert signs(v)==signs(left)+list(suffix)
            n = len(signs(left))
            hit = known(v,s)
            pool[suffix,n].append((s,hit))
            pieces[suffix,"Cut"].append((s,n,hit,known(left,s)))
    for _,g,(p,l,i) in ends.places(t,words):
        v = words[p,l,i]
        left = words.get((p,l,i-1))
        if v not in ("sy","dy") or not left:
            continue
        s = sheets[p]
        place = ("Middle","Plant","End")[g]
        pieces[v,place].append((s,len(signs(left)),known(left+v,s),known(left,s)))
    for suffix in ("dy","sy"):
        for place in ("Plant","End","Middle","Cut"):
            cases = pieces[suffix,place]
            paired = []
            for s,n,hit,alone in cases:
                if place=="Cut":
                    continue
                other = [r for sh,r in pool[suffix,n] if sh!=s]
                if other:
                    paired.append((hit,np.mean(other)))
            yield ["Fake" if seed else "Book",seed,suffix,place,len(cases),
                   sum(c[2] for c in cases),sum(c[3] for c in cases),len(paired),
                   sum(h for h,_ in paired),round(float(sum(k for _,k in paired)),6)]


def rows():
    t,w,_ = ends.visitor.context()
    yield from score(t,w,0)
    def trial(seed):
        words = ends.warm.generate(dict(t,on=False),seed,"Little",w,ends.code)
        return list(score(t,words,seed))
    with ThreadPoolExecutor(3) as pool:
        for result in pool.map(trial,[607000+i*100 for i in range(12)]):
            yield from result


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-left.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("text seed ending where cases joined alone matched found split".split())
        wr.writerows(data)
    for j,row in enumerate(data[:8]):
        print(*row)
        print("fake totals",np.array([r[4:] for r in data[8+j::8]]).sum(0).round(4))
