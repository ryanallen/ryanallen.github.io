"""Give a spelling at most one vote in each section or on each page."""
from collections import Counter,defaultdict
import csv
import importlib
from itertools import groupby
import re

import grid

prior = importlib.import_module("star-before-ee")
sites = importlib.import_module("star-double-sites")


def samples():
    t,w,_ = sites.other.around.warm.long.layout()
    gaps = sites.other.around.check.marks(t,w)
    for label,kind in [("Baths","biological"),("Stars","stars")]:
        names = [l for p,ls in zip(t["pages"],t["lines"],strict=True) if p[4]==kind
                 for _,_,_,_,l in ls if (p[0],l) not in gaps]
        for name,space,d in sites.readings.copies(set(names)):
            for mode in (["Plain","Numbered"] if name=="RF" else ["Plain"]):
                pages = defaultdict(list)
                def ok(w):
                    return w.isalpha() if mode=="Plain" else bool(re.fullmatch(r"(?:[a-z]|@[0-9]{3})+",w))
                for l in names:
                    for keep,g in groupby(d.get(l,[]),key=ok):
                        if keep:
                            words = list(g)
                            if len(words)>=3:
                                pages[l.split(".")[0]].append(words)
                yield label,name,space,mode,pages


def flag(w):
    i = w.index("ee")
    return i>0 and w[i-1] in "ktpf",w[i+2:i+3]=="d"


def leave(words):
    counts = Counter(words)
    bins = Counter(flag(w) for w in words)
    def diff(w):
        x = bins.copy()
        if w:
            x[flag(w)] -= counts[w]
        def rate(t):
            return 100*x[t,True]/(x[t,True]+x[t,False])
        return rate(True)-rate(False)
    worst = min(counts,key=lambda w:(diff(w),w))
    return round(diff(None),6),worst,counts[worst],round(diff(worst),6)


def rows():
    ref = {(r["section"],r["source"],r["spaces"],r["words"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-before-ee.tsv")}
    for section,source,space,mode,pages in samples():
        for exclude in ("All","Omit"):
            words = {p:[w for a in rows for w in a if "ee" in w and (exclude=="All" or not w.startswith("qo"))]
                     for p,rows in pages.items()}
            full = [w for a in words.values() for w in a]
            if mode=="Plain":
                r = ref[section,source,space,exclude]
                assert len(full)==int(r["tall"])+int(r["other"])
            info = leave(full)
            for label,groups in [("Section",[set(full)]),("Page",[set(a) for a in words.values()])]:
                n,d,x,m,e,y,_,avg,chance = prior.measure(groups,False)
                yield [section,source,space,mode,exclude,label,n,d,m,e,round(x-y,6),avg,chance,*info]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-ee-once.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section source spaces mode words unit tall td other od gap mean chance full omit count left".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[2]=="Closed" and r[4]=="Omit":
            print(*r)
