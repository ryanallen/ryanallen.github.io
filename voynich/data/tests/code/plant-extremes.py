"""Compare both ends of the length distribution on lines with one picture break."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import re

import grid
import numpy as np

around = importlib.import_module("plant-around")
readers = around.check.readers
shape = around.warm.long.unused.shape


def copies(pages):
    assert len(pages)==78 and pages<=readers.t.DEV
    for name,fn in [("ZL",None),("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        raw = (readers.t.working_lines(grid.ROOT/"sources/voynich-nu/data"/fn,pages) if fn else
               (line for p in sorted(pages) for line in (grid.TEXT/(p+".txt")).read_text(encoding="utf8").splitlines()))
        source = {}
        for line in raw:
            m = re.match(r"<([^,>]+),[@+=*&~/]P[^>]*>\s*(.*)",line)
            if not m or m[2].count("<->")!=1:
                continue
            assert m[1] not in source
            source[m[1]] = m[2].split("<->")
        print(name,"single markers",len(source))
        for split in [False,True]:
            yield name,split,{l:[grid.words_of(grid.clean(part),split) for part in pair] for l,pair in source.items()}


def compare(data):
    out = {}
    for l,(a,b) in data.items():
        if len(a)<2 or not b or not a[-1].isalpha():
            continue
        others = [shape(x)[1] for x in a[1:-1]+b[1:-1] if x.isalpha()]
        if others:
            out[l] = (shape(a[-1])[1],others)
    return out


def score(name,rule,seed,data,lines):
    near = []
    rest = []
    longer = []
    for l in sorted(lines):
        n,sizes = data[l]
        near.append(n)
        rest.append([np.mean(np.array(sizes)<=2),np.mean(np.array(sizes)>=7),np.mean(sizes)])
        big = [v for v in sizes if v>2]
        if n>2 and big:
            longer.append([n,np.mean(big)])
    x = np.array(near)
    a,b,c = np.mean(rest,axis=0)
    return [name,rule,seed,len(data),len(lines),sum(x<=2),a*len(lines),sum(x>=7),b*len(lines),
            x.mean(),c,len(longer),*np.mean(longer,axis=0)]


def rows():
    t,w,_ = around.tiny.context()
    pages = {p[0] for p in t["pages"][2:]}
    gaps = around.check.marks(t,w)
    real = around.layouts(t,gaps,0)
    positions = {(l,p): (g[0],n) for p0,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
                 for p in [p0[0]] for n,_,_,_,l in ls if len(g:=gaps.get((p,l),[]))==1}
    def measured(words):
        d = {}
        for (l,p),(j,n) in positions.items():
            ws = [words.get((p,l,i),"?") for i in range(n)]
            d[l] = (ws[:j],ws[j:])
        return compare(d)

    loci = {l for l,p in positions}
    versions = {(name,split):compare({l:v for l,v in src.items() if l in loci})
                for name,split,src in copies(pages)}
    same = set.intersection(*(set(x) for x in versions.values()))
    assert all(versions["ZL",False][l]==measured_line for l,measured_line in measured(w).items() if l in same)
    for (name,split),out in versions.items():
        yield score(name,"Split" if split else "Join",0,out,same)

    def one(seed):
        words = around.warm.generate(real,seed,"",w,around.tiny.size.node)
        return score("Made","Join",seed,measured(words),same)

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(one,range(590000,590012))


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-extremes.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed eligible used short other long large mean base n more usual".split())
        for row in data:
            line = [round(float(v),6) if isinstance(v,float) else v for v in row]
            wr.writerow(line)
            if not row[2]:
                print(*line)
    values = np.array([r[3:] for r in data[6:]])
    print("made",values.mean(0).round(4),values.min(0).round(4),values.max(0).round(4))
