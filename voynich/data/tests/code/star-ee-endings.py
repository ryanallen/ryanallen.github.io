"""Separate the choice of y or dy after ee from other continuations."""
from collections import defaultdict
import csv
import importlib

import grid

once = importlib.import_module("star-ee-once")


def rows():
    for section,source,space,mode,pages in once.samples():
        for remove in (False,True):
            words = {p:[w for a in rows for w in a if "ee" in w and not (remove and w.startswith("qo"))]
                     for p,rows in pages.items()}
            endings = defaultdict(set)
            for ws in words.values():
                for w in ws:
                    k = w.index("ee")+2
                    endings[w[:k]].add(w[k:])
            both = {k for k,v in endings.items() if {"dy","y"}<=v}
            def yes(w,rule):
                i = w.index("ee")+2
                pair = w[i:] in ("y","dy")
                if rule=="Others":
                    return not pair
                return pair and (rule=="Either" or w[:i] in both)
            for key in ("Either","Both","Others"):
                groups = [[w for w in ws if yes(w,key)] for ws in words.values()]
                kinds = set(w for ws in groups for w in ws)
                for unit,parts in [("Page",groups),("Section",[kinds])]:
                    tall = sum(once.flag(w)[0] for a in parts for w in a)
                    if not tall or tall==sum(map(len,parts)):
                        n,d,m,e = tall,sum(once.flag(w)==(True,True) for a in parts for w in a),sum(map(len,parts))-tall,sum(once.flag(w)==(False,True) for a in parts for w in a)
                        gap,variable,expected,chance = -999,0,-1,-1
                    else:
                        n,d,x,m,e,y,variable,expected,chance = once.prior.measure(parts,False)
                        gap = round(x-y,5)
                    yield [section,source,space,mode,"Omit" if remove else "All",key,unit,len(kinds),
                           n,d,m,e,gap,variable,expected,chance]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-ee-endings.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section source spaces mode words rule unit spellings tall td other od gap change mean chance".split())
        wr.writerows(data)
    print(len(data),sum(r[-1]<0 for r in data))
    for r in data:
        if r[2]=="Closed" and r[4]=="Omit" and (r[1]=="ZL" or (r[5]=="Both" and r[6]=="Page")):
            print(*r)
