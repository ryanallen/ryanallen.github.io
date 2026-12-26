"""Check repeated word pairs across and down at breaks for pictures."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

ends = importlib.import_module("plant-ends")
code = ends.code.replace("  lines.push","  w.p.pictureList=true;\n  lines.push")


def layouts(t,w):
    pages,blocks,edges = [],[],[]
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        lines = []
        mark = []
        for n,ps,pe,g,l in ls:
            line = [(p[0],l,i) for i in range(n)]
            lines.append(line)
            for i in range(1,n):
                if i not in g and line[i-1] in w and line[i] in w:
                    edges.append((p[1],line[i-1],line[i]))
            if len(g)==1 and 0<g[0]<n:
                a,b = line[:g[0]],line[g[0]:]
                valid = all(x in w for x in (a[0],a[-1],b[0],b[-1]))
                mark.append((a,b) if valid else None)
            else:
                mark.append(None)
        starts = {}
        i = 0
        while i+1<len(lines):
            if mark[i] and mark[i+1] and not ls[i][2] and not ls[i+1][1]:
                a,b = mark[i]
                c,d = mark[i+1]
                starts[i] = a+c+b+d
                blocks.append((p[1],a,b,c,d))
                i += 2
            else:
                i += 1
        flat = sum(lines,[])
        down = sum([starts.get(i,line) for i,line in enumerate(lines) if i-1 not in starts],[])
        assert sorted(flat)==sorted(down)
        pages.append((flat,down))
    return pages,blocks,edges


def rows(details=None):
    t,w,_ = ends.visitor.context()
    pages,blocks,edges = layouts(t,w)
    def score(name,seed,words):
        where = defaultdict(set)
        for s,x,y in edges:
            where[words[x],words[y]].add(s)
        result = []
        for s,a,b,c,d in blocks:
            def hit(x,y):
                return int(bool(where.get((words[x[-1]],words[y[0]]),set())-{s}))
            result.append([hit(a,b),hit(c,d),hit(a,d),hit(c,b),hit(a,c),hit(b,d)])
        totals = [name,seed,len(blocks),len(edges),*np.sum(result,axis=0)]
        return totals if details is None else details(totals,blocks,where,words)
    yield score("Book",0,w)
    for name,source in [("Italian",grid.read_ricette((grid.CONTROLS/"ricette-raw.txt").read_text(encoding="utf8"))),
                         ("Latin",grid.read_macer(grid.MACER.read_text(encoding="utf8")))]:
        words = [u for line in source for u in grid.words_of(line["body"],False) if "?" not in u]
        size = sum(len(a) for a,b in pages)
        for seed in range(635001,635021):
            rng = random.Random(seed)
            i = rng.randrange(len(words)-size+1)
            across,below,shuffled = {},{},{}
            for keys,down in pages:
                part = words[i:i+len(keys)]
                across.update(zip(keys,part,strict=True))
                below.update(zip(down,part,strict=True))
                rng.shuffle(part)
                shuffled.update(zip(keys,part,strict=True))
                i += len(keys)
            for r,values in [("Rows",across),("Columns",below),("Mixed",shuffled)]:
                yield score(name+r,seed,values)

    def trial(seed):
        values = ends.warm.generate(dict(t,on=False),seed,"List",w,code)
        return score("Fake",seed,values)
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[635100+j*100 for j in range(6)])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-direction.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed blocks edges top bottom lower upper left right".split())
        wr.writerows(data)
    print(data[0])
    for r in dict.fromkeys(row[0] for row in data):
        x = np.array([row[4:] for row in data if row[0]==r]).reshape(-1,3,2).sum(axis=2)
        print(r,x.mean(0),sum(x[:,0]>x[:,2]),sum(x[:,0]<x[:,2]))
