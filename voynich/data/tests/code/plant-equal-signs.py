"""Compare full matching passages after equalizing lengths within each line."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import itertools
import random

import grid
import numpy as np

ten = importlib.import_module("plant-ten-signs")
longer = ten.longer


def measure(lines):
    starts = defaultdict(list)
    for sheet,line in lines:
        for i in range(len(line)-9):
            starts[line[i:i+10]].append((sheet,line,i))
    passages = Counter()
    common = 0
    for key,sites in starts.items():
        if len({s for s,_,_ in sites})<2:
            continue
        common += 1
        for (s,a,i),(t,b,j) in itertools.combinations(sites,2):
            if s==t or (i and j and a[i-1]==b[j-1]):
                continue
            n = 10
            while i+n<len(a) and j+n<len(b) and a[i+n]==b[j+n]:
                n += 1
            passages[a[i:i+n]] += 1
    return [sum(map(len,starts.values())),common,len(passages),sum(passages.values()),
            max(map(len,passages),default=0),passages[ten.target]]


def rows():
    t,w,_ = longer.direction.ends.visitor.context()
    key,space,parts,base = next(ten.shifts.sources())
    assert (key,space)==("ZL","Closed")
    pages = {line:p[0] for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
             for n,_,_,g,line in ls if not g}
    keys = {(line,i):(pages[line],line,i) for _,slots in parts for line,i in slots}
    def join(words):
        return [(s,tuple(u for k in slots for u in longer.signs(words[k]))) for s,slots in parts]
    ref = join(base)
    old = {int(r["seed"]):[int(r[j]) for j in ("places","repeated","longest")]
           for r in grid.read_tsv(grid.ROOT/"meaning/plant-ten-signs.tsv")
           if r["source"] in ("ZL","More") and r["spaces"]=="Closed"}
    def check(lines,seed):
        a = measure(lines)
        assert [a[0],a[1],a[4]]==old[seed]
        return a
    yield ["Full",0,"Both","Book",*check(ref,0)]
    def trial(job):
        name,seed = job
        if name=="More":
            fake = longer.direction.ends.warm.generate(dict(t,on=True),seed,"More",w,longer.code)
            words = {k:fake[v] for k,v in keys.items()}
        else:
            words = base.copy()
            rng = random.Random(seed)
            for _,line in parts:
                bag = [words[k] for k in line]
                rng.shuffle(bag)
                words.update(zip(line,bag,strict=True))
        other = join(words)
        check(other,seed)
        out = []
        for side in ("Start","End"):
            a,b = [],[]
            for (s,x),(t2,y) in zip(ref,other,strict=True):
                assert s==t2
                n = min(len(x),len(y))
                assert n>0
                a.append((s,x[:n] if side=="Start" else x[-n:]))
                b.append((s,y[:n] if side=="Start" else y[-n:]))
            u,v = measure(a),measure(b)
            assert u[0]==v[0]
            out.extend([[name,seed,side,"Book",*u],[name,seed,side,name,*v]])
        return out
    jobs = [("Mixed",j) for j in range(669001,669020)]+[("More",669000+100*j) for j in range(16)]
    with ThreadPoolExecutor(3) as pool:
        for group in pool.map(trial,jobs):
            yield from group


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-equal-signs.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("test seed side text places ten passages pairs longest target".split())
        wr.writerows(data)
    print(data[0])
    for rule,side in itertools.product(("Mixed","More"),("Start","End")):
        a,b = (np.array([r[4:] for r in data if r[0]==rule and r[2]==side and r[3]==name])
               for name in ("Book",rule))
        print(rule,side,a.mean(0).round(3),b.mean(0).round(3),np.sum(a>b,axis=0),np.sum(a==b,axis=0))
