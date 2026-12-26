"""Look for runs of ten or more joined signs regardless of word boundaries."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

shifts = importlib.import_module("plant-shifts")
longer = importlib.import_module("plant-long-memory")
target = tuple(longer.signs("chaiinchcthyctho"))
assert len(target)==10


def measure(name,space,seed,parts,words):
    pieces = {u:tuple(longer.signs(u)) for u in set(words.values())}
    lines = [(s,sum((pieces[words[k]] for k in slots),())) for s,slots in parts]
    by = defaultdict(list)
    for s,line in lines:
        for i in range(len(line)-9):
            by[line[i:i+10]].append((s,line[i:]))
    common = {k:v for k,v in by.items() if len({s for s,_ in v})>1}
    def length(starts):
        n = 10
        here = {u[:n] for s,u in starts}
        while here:
            n += 1
            matches = defaultdict(set)
            for sheet,u in starts:
                if len(u)>=n and u[:n-1] in here:
                    matches[u[:n]].add(sheet)
            here = {k for k,v in matches.items() if len(v)>1}
        return n-1
    maxlen = {k:length(v) for k,v in common.items()}
    return [name,space,seed,sum(map(len,by.values())),len(common),sum(v>10 for v in maxlen.values()),
            max(maxlen.values(),default=0),maxlen.get(target,0)]


def rows():
    t,w,_ = longer.direction.ends.visitor.context()
    for name,space,parts,base in shifts.sources():
        if (name,space)==("ZL","Closed"):
            fakeparts = parts
            pages = {line:p[0] for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
                     for n,_,_,g,line in ls if not g}
            keys = {(line,i):(pages[line],line,i) for _,slots in parts for line,i in slots}
            assert all(w[k]==base[a] for a,k in keys.items())
        for seed in [0,*range(669001,669020)]:
            words = base.copy()
            if seed:
                rng = random.Random(seed)
                for _,line in parts:
                    bag = [words[k] for k in line]
                    rng.shuffle(bag)
                    words.update(zip(line,bag,strict=True))
            yield measure(name,space,seed,parts,words)
    def trial(seed):
        fake = longer.direction.ends.warm.generate(dict(t,on=True),seed,"More",w,longer.code)
        return measure("More","Closed",seed,fakeparts,{a:fake[k] for a,k in keys.items()})
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[669000+100*j for j in range(16)])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-ten-signs.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed places repeated longer longest target".split())
        wr.writerows(data)
    for i in range(0,120,20):
        a = np.array([r[3:] for r in data[i+1:i+20]])
        print(data[i],a.mean(0).round(3),np.sum(a>=data[i][3:],axis=0))
    a = np.array([r[3:] for r in data[120:]])
    print("Fake",a.mean(0).round(4),a.min(0),a.max(0),np.sum(a>=data[0][3:],axis=0))
