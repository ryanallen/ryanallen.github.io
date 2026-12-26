"""Restore or move marked picture breaks on the same working plant layouts."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid

check = importlib.import_module("plant-breaks")
tiny = importlib.import_module("plant-tiny")
warm = tiny.warm


def layouts(t,gaps,seed):
    lines = []
    rng = random.Random(seed)
    for p,ls in zip(t["pages"],t["lines"],strict=True):
        page = []
        for n,ps,pe,_,locus in ls:
            g = gaps.get((p[0],locus),[])
            if seed:
                g = sorted(rng.sample(range(1,n),len(g)))
            page.append([n,ps,pe,g,locus])
        lines.append(page)
    return dict(t,lines=lines)


def rows():
    t,w,score = tiny.context()
    gaps = check.marks(t,w)
    pages = {p[0] for p in t["pages"][2:]}
    mid = [(p[0],l,i) for p,ls in zip(t["pages"],t["lines"],strict=True) if p[0] in pages
           for n,_,_,_,l in ls for i in range(1,n-1) if (p[0],l,i) in w]
    actual = {k for k in mid if k[2]+1 in gaps.get(k[:2],[])}
    assert len(mid)==4051 and len(actual)==378

    def report(rule,seed,placed,words):
        at = {(p[0],l,j-1) for p,ls in zip(placed["pages"],placed["lines"],strict=True)
              for n,_,_,g,l in ls for j in g} & set(mid)
        hits = {k for k in mid if words[k]=="sy"}
        return [rule,seed,len(at),len(at&actual),len(hits),len(hits&actual),len(hits&at),*score(words)]

    real = layouts(t,gaps,0)
    yield report("Book",0,real,w)

    def one(pair):
        seed,rule = pair
        placed = t if rule.startswith("None") else real if rule.startswith("Book") else layouts(t,gaps,seed)
        drawn = tiny.change(placed,tiny.rules["Tiny"]) if rule.endswith("Twice") else placed
        return report(rule,seed,placed,warm.generate(drawn,seed,rule,w,tiny.size.node))

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(one,[(i,r+x) for i in range(588000,588012)
                                 for x in ["Once","Twice"] for r in ["None","Moved","Book"]])


if __name__ == "__main__":
    import numpy as np
    data = list(rows())
    with (grid.ROOT/"meaning/plant-around.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed placed match sy actual before tiny mean gap page sheet total pairs once common".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
    for r in dict.fromkeys(row[0] for row in data):
        a = np.array([row[2:] for row in data if row[0]==r])
        print(r,a.mean(0).round(4),a[:,3].min(),a[:,3].max(),flush=True)
