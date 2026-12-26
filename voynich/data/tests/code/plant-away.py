"""Try the same choice before a drawing on other hands and kinds of page."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

little = importlib.import_module("plant-little")
around = little.second.around
warm = around.warm


def rows():
    t,w,_ = warm.long.layout()
    assert len(t["pages"])==169 and all(p[3:]==["1","herbal"] for p in t["pages"][:2])
    gaps = around.check.marks(t,w)
    real = around.layouts(t,gaps,0)
    w = {k:v for k,v in w.items() if k[0] not in {t["pages"][0][0],t["pages"][1][0]}}
    groups = defaultdict(list)
    for p,ls in zip(real["pages"][2:],real["lines"][2:],strict=True):
        label = ("First" if p[3]=="1" else "Second" if p[3]=="2" else "Other") if p[4]=="herbal" else "Rest"
        for n,ps,pe,g,l in ls:
            for j in g:
                k = p[0],l,j-1
                if j>=2 and k in w:
                    groups[label].append(k)
    assert len(groups["First"])==378

    def score(words,rule,seed):
        for name,keys in groups.items():
            sizes = [warm.long.unused.shape(words[k])[1] for k in keys]
            yield [name,rule,seed,len({k[0] for k in keys}),len(keys),sum(n<=2 for n in sizes),
                   np.mean(sizes),*(sum(words[k] in (x,x+"y") for k in keys) for x in "sdr"),
                   sum(words[k]=="sy" for k in keys)]

    yield from score(w,"Book",0)
    def one(pair):
        rule,seed = pair
        out = warm.generate(real,seed,rule,w,little.node)
        return list(score(out,rule,seed))

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(one,[(r,i) for i in range(597000,597016) for r in ["Same","Little"]]):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-away.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("part rule seed pages words tiny mean s d r sy".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
    for part in dict.fromkeys(row[0] for row in data):
        book,same,new = [np.array([r[5:] for r in data if r[:2]==[part,name]]) for name in ["Book","Same","Little"]]
        print(next(r for r in data if r[0]==part))
        print(same.mean(0).round(4),new.mean(0).round(4),(abs(new-book)<abs(same-book)).sum(0))
