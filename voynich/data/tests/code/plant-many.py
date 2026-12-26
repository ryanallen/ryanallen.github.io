"""Count one line at a time when there are several breaks for pictures."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from math import prod
from statistics import mean

import grid

join = importlib.import_module("plant-join")
around = join.around


def compare(t,words,seed):
    scope = defaultdict(set)
    sheet = {p[0]:p[1] for p in t["pages"][2:]}
    for (p,l,i),word in words.items():
        scope[word].add(sheet[p])
    normal = defaultdict(list)
    cases = defaultdict(lambda:defaultdict(list))
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        page,s = p[:2]
        for n,ps,pe,g,l in ls:
            for j in range(1,n):
                a,b = words.get((page,l,j-1)),words.get((page,l,j))
                if not a or not b:
                    continue
                lens = len(join.signs(a)),len(join.signs(b))
                hit = int(bool(scope.get(a+b,set())-{s}))
                if j in g:
                    cases["Single" if len(g)==1 else "Several"][l].append((s,lens,hit))
                elif j-1 not in g and j+1 not in g:
                    normal[lens].append((s,hit))
    for label,lines in sorted(cases.items()):
        pairs = [p for row in lines.values() for p in row]
        matches = []
        for row in lines.values():
            draws = [[v for q,v in normal[lens] if q!=s] for s,lens,h in row]
            if not all(draws):
                continue
            observed = [h for s,lens,h in row]
            rates = [mean(x) for x in draws]
            matches.append((int(any(observed)),1-prod(1-r for r in rates),mean(observed),mean(rates)))
        allhits = sum(any(x[2] for x in row) for row in lines.values())
        h,r,per,base = zip(*matches)
        yield [seed,label,len(lines),allhits,len(pairs),sum(k for s,l,k in pairs),
               sum(sum(l)<=5 for s,l,k in pairs),sum(max(l)<=2 for s,l,k in pairs),
               len(matches),sum(h),sum(r),100*mean(per),100*mean(base)]


def rows():
    t,w,_ = around.tiny.context()
    real = around.layouts(t,around.check.marks(t,w),0)
    yield from compare(real,w,0)
    def one(seed):
        made = around.warm.generate(real,seed,"",w,around.tiny.size.node)
        return list(compare(real,made,seed))

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(one,range(590000,590012)):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-many.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed part lines any pairs hits small both used got expect rate other".split())
        for row in data:
            wr.writerow([round(v,6) if isinstance(v,float) else v for v in row])
    for r in data[:2]:
        print(*r)
        fake = [v[2:] for v in data[2:] if v[1]==r[1]]
        print([round(mean(c),4) for c in zip(*fake)],"any",[v[1] for v in fake])
