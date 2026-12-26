"""How much room do the lines use on the four short pages?

    python tools/pages-width.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

boxes=importlib.import_module("room-lost-words")
widths={"f10r":2691,"f10v":2839,"f11r":2672,"f11v":2825,"f13r":2601,"f13v":2812,
        "f14r":2662,"f14v":2812,"f15r":2648,"f15v":2835,"f49r":2837,"f49v":2935,
        "f52r":2826,"f52v":2935,"f53r":2793,"f53v":2940,"f56r":2793,"f56v":2979}


def rows():
    raw=boxes.raw(widths)
    data=defaultdict(list)
    for line in grid.read_voynich():
        p=line["page"]
        if p not in widths or line["unit"]!="P" or line["sequence"]:
            continue
        words=grid.words_of(line["body"],False)
        use=[w for w in words if w.isalpha()]
        if not use:
            continue
        coords=[raw.get((line["locus"],j+1)) for j in range(len(words))]
        span=adjusted=gap=None
        if all(c and c[7][:1].isdigit() and 0<=int(c[2])<int(c[4])<=widths[p] for c in coords):
            left,right=np.array([(int(c[2]),int(c[4])) for c in coords]).T/widths[p]
            if (np.diff(left)>0).all():
                span=right[-1]-left[0]
                spaces=left[1:]-right[:-1]
                gap=int((spaces>.05).any())
                adjusted=span-np.maximum(0,spaces-.05).sum()
        data[p].append((len(use),sum(len(grid.eva_signs(w)) for w in use),span,adjusted,gap))
    for p in widths:
        group=[v for q in widths if (int(q[1:-1])<20)==(int(p[1:-1])<20) and q!="f11v"
               for v in data[q] if v[2] is not None]
        unit=sum(v[3] for v in group)/sum(v[0] for v in group)
        block=data[p]
        good=[v for v in block if v[2] is not None]
        n=sum(v[0] for v in block)
        made=np.full(sum(v[0] for v in good),unit)
        yield [p,len(block),n,n/len(block),sum(v[1] for v in block)/n,len(good),
               sum(v[4] for v in good),*([100*np.mean([v[j] for v in good]) for j in (2,3)]
               +[100*made.sum()/len(good)] if good else ["-"]*3)]


def main():
    with (grid.ROOT/"meaning/pages-width.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page lines words per letters usable gaps width adjusted marks".split())
        for row in rows():
            vals=[round(float(v),4) if isinstance(v,float) else v for v in row]
            w.writerow(vals)
            print(*vals)


if __name__=="__main__":
    main()
