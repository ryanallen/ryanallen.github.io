"""Keep the number of picture breaks after readable middle words on each line."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

around = importlib.import_module("plant-around")


def setup(t,w):
    gaps = around.check.marks(t,w)
    real = around.layouts(t,gaps,0)
    pages = [p[0] for p in t["pages"][2:]]
    rng = random.Random(590)
    keys,classes = [],[]
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        for n,_,_,_,l in ls:
            places = [i for i in range(1,n-1) if (p[0],l,i) in w]
            if not places:
                continue
            bs = set(gaps.get((p[0],l),[]))
            movable = [i+1 for i in places]
            fixed = bs-set(movable)
            many = len(bs)-len(fixed)
            keys.extend((p[0],l,i) for i in places)
            def sides(boundaries):
                return [int(i+1 in boundaries)+2*int(i in boundaries) for i in places]
            entries = [sides(bs)]
            if many:
                entries.extend(sides(fixed|set(rng.sample(movable,many))) for _ in range(999))
            else:
                entries *= 1000
            classes.append(np.array(entries,dtype=np.uint8))
    side = np.hstack(classes)
    assert len(keys)==4051 and np.all((side%2).sum(1)==378)
    groups = {"All":set(pages),"Early":set(pages[:39]),"Late":set(pages[39:]),"Single":set(pages)}
    return real,keys,side,{name:[i for i,k in enumerate(keys) if k[0] in ps and
                                  (name!="Single" or len(gaps.get(k[:2],[]))==1)]
                             for name,ps in groups.items()}


def rows():
    t,w,_ = around.tiny.context()
    real,keys,side,groups = setup(t,w)
    def score(words,seed):
        for group,ix in groups.items():
            counts = np.bincount(side[0,ix],minlength=4)
            for x in "srd":
                use = [i for i in ix if words[keys[i]] in (x,x+"y")]
                places = side[:,use]
                hits = np.bincount(places[0],minlength=4)
                by = Counter(keys[i][0] for i in use if side[0,i]==1)
                test = (places==1).sum(1)
                yield [seed,group,x,*counts,*hits,len(by),max(by.values(),default=0),
                       test[1:].mean(),(test[1:]>=test[0]).sum()]

    yield from score(w,0)
    def one(seed):
        return list(score(around.warm.generate(real,seed,"",w,around.tiny.size.node),seed))

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(one,range(590000,590012)):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-sides.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed part sign neither before after both free left right between pages largest mixed high".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for r in data[:12]:
        made = np.array([row[8] for row in data[12:] if row[1:3]==r[1:3]])
        print(*r,"invented",round(made.mean(),3),max(made))
