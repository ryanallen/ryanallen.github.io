"""Check the effect of retaining numbered spellings as printed."""
import re
from collections import Counter
import csv
import importlib
from itertools import groupby

import grid
import numpy as np

sites = importlib.import_module("star-double-sites")


def sources(accept):
    t,w,_ = sites.other.around.warm.long.layout()
    gaps = sites.other.around.check.marks(t,w)
    for label,kind in [("Baths","biological"),("Stars","stars")]:
        names = [l for p,ls in zip(t["pages"],t["lines"],strict=True) if p[4]==kind
                 for _,_,_,_,l in ls if (p[0],l) not in gaps]
        for name,space,d in sites.readings.copies(set(names)):
            lines = []
            for l in names:
                for ok,g in groupby(d.get(l,[]),key=accept):
                    if ok:
                        words = list(g)
                        if len(words)>=3:
                            lines.append(words)
            yield label,name,space,lines


def score(lines,top):
    freq = Counter(w for a in lines for w in a)
    keys = top+[w for w in ["qokeey","qokeedy"] if w not in top]
    index = {w:i for i,w in enumerate(keys)}
    observed = Counter(x for a in lines for x,y in zip(a,a[1:]) if x==y)
    lengths = Counter((w,len(list(g))) for a in lines for w,g in groupby(a))
    places = Counter(w for a in lines for w in a[:-1])
    rng = np.random.default_rng(715000)
    totals = np.zeros((999,len(keys)),dtype=int)
    for a in lines:
        nums = np.array([index.get(w,-1) for w in a])
        if not any(n>1 and w>=0 for w,n in Counter(nums).items()):
            continue
        mixed = nums[np.argsort(rng.random((999,len(a))),axis=1)]
        i,j = np.where((mixed[:,1:]==mixed[:,:-1])&(mixed[:,1:]>=0))
        np.add.at(totals,(i,mixed[i,j]),1)
    most = max(observed[w] for w in top)
    together = sum(observed[w] for w in top)
    all_hits = int(np.sum(totals[:,:10].sum(axis=1)>=together))
    max_hits = int(np.sum(totals[:,:10].max(axis=1)>=most))
    for i,w in enumerate(keys):
        yield [sum(freq.values()),i+1 if i<10 else 0,w,freq[w],places[w],lengths[w,2],lengths[w,3],
               observed[w],round(totals[:,i].mean(),6),int(np.sum(totals[:,i]>=observed[w])),
               together,most,all_hits,max_hits]



def rows():
    copies = {}
    for mode,accept in [("Plain",str.isalpha),("Numbered",lambda w:bool(re.fullmatch(r"(?:[a-z]|@[0-9]{3})+",w)))]:
        for section,name,space,lines in sources(accept):
            if name=="RF" or (name=="ZL" and space=="Closed" and mode=="Plain"):
                copies[section,name,space,mode] = lines
    def ten(lines):
        freq = Counter(w for a in lines for w in a)
        return sorted(freq,key=lambda w:(-freq[w],w))[:10]
    for section in ["Baths","Stars"]:
        reference = ten(copies[section,"ZL","Closed","Plain"])
        for space in ["Closed","Open"]:
            old = ten(copies[section,"RF",space,"Plain"])
            for mode in ["Plain","Numbered"]:
                lines = copies[section,"RF",space,mode]
                for label,top in [("Own",ten(lines)),("Old",old),("ZL",reference)]:
                    result = list(score(lines,top))
                    total,most,above,peak = result[0][-4:]
                    yield [section,space,mode,label,len(lines),sum(map(len,lines)),
                           sum(len(a)-1 for a in lines),sum("@" in w for a in lines for w in a),
                           total,most,above,peak," ".join(top)]


if __name__=="__main__":
    data = list(rows())
    base = {(r["section"],r["spaces"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-neal.tsv") if r["source"]=="RF"}
    for row in data:
        if row[2:4]==["Plain","Own"]:
            assert row[8:12]==[int(base[row[0],row[1]][k]) for k in ("ten","most","total","peak")]
    with (grid.ROOT/"meaning/star-keep-numbers.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section spaces mode list stretches words places marks total high matches peak which".split())
        wr.writerows(data)
    for r in data:
        if r[1]=="Closed" or r[3]=="Own":
            print(*r)
