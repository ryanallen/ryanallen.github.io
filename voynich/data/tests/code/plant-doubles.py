"""Count adjacent copies of daiin and compare with mixing words on lines and pages."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

ten = importlib.import_module("plant-ten-signs")
longer = ten.longer
favorite = "daiin"


def measure(parts,words):
    pages = defaultdict(Counter)
    edges = Counter()
    doubles = Counter()
    signs = tuple(longer.signs(favorite*2))
    expected = alternate = 0.
    hits = others = size = count = 0
    for s,slots in parts:
        line = [words[k] for k in slots]
        c = Counter(line)
        p = slots[0][0].split(".")[0]
        pages[p].update(line)
        n = len(line)
        edges[p] += n-1
        size += n
        count += c[favorite]
        expected += c[favorite]*(c[favorite]-1)/n
        alternate += sum(k*(k-1) for w,k in c.items() if w!=favorite)/n
        joined = tuple(g for w in line for g in longer.signs(w))
        hits += sum(joined[i:i+len(signs)]==signs for i in range(len(joined)-len(signs)+1))
        for a,b in zip(line,line[1:]):
            if a==b:
                if a==favorite:
                    doubles[s] += 1
                else:
                    others += 1
    page = 0.
    for p,c in pages.items():
        n = sum(c.values())
        page += edges[p]*c[favorite]*(c[favorite]-1)/(n*(n-1))
    total = sum(doubles.values())
    assert hits>=total
    cross = (total*total-sum(k*k for k in doubles.values()))//2
    return [size,count,hits,total,len(doubles),cross,round(expected,6),round(page,6),others,round(alternate,6)]


def rows():
    t,w,_ = longer.direction.ends.visitor.context()
    _,_,parts,base = next(ten.shifts.sources())
    pages = {line:p[0] for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
             for n,_,_,g,line in ls if not g}
    keys = {(line,i):(pages[line],line,i) for _,slots in parts for line,i in slots}
    assert all(w[k]==base[a] for a,k in keys.items())
    yield ["Book",0,*measure(parts,base)]
    def trial(seed):
        fake = longer.direction.ends.warm.generate(dict(t,on=True),seed,"More",w,longer.code)
        return ["More",seed,*measure(parts,{a:fake[k] for a,k in keys.items()})]
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[669000+100*j for j in range(16)])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-doubles.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed words daiin hits doubles sheets pairs line page others expected".split())
        wr.writerows(data)
    print(data[0])
    a = np.array([r[2:] for r in data[1:]])
    print(a.mean(0).round(4),a.min(0),a.max(0),np.sum(a>data[0][2:],axis=0))
    print("More than expected",sum(a[:,3]>a[:,6]),sum(a[:,3]>a[:,7]),sum(a[:,8]>a[:,9]))
