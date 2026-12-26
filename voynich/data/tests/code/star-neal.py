"""Compare repeated words on the working star and bathing pages."""
from collections import Counter
import csv
import importlib
from itertools import groupby

import grid
import numpy as np

sites = importlib.import_module("star-double-sites")


def sources():
    t,w,_ = sites.other.around.warm.long.layout()
    gaps = sites.other.around.check.marks(t,w)
    for label,kind in [("Baths","biological"),("Stars","stars")]:
        names = [l for p,ls in zip(t["pages"],t["lines"],strict=True) if p[4]==kind
                 for _,_,_,_,l in ls if (p[0],l) not in gaps]
        for name,space,d in sites.readings.copies(set(names)):
            lines = []
            for l in names:
                for ok,g in groupby(d.get(l,[]),key=str.isalpha):
                    if ok:
                        words = list(g)
                        if len(words)>=3:
                            lines.append(words)
            yield label,name,space,lines


def score(lines):
    freq = Counter(w for a in lines for w in a)
    top = sorted(freq,key=lambda w:(-freq[w],w))[:10]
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


if __name__=="__main__":
    data = []
    for label,name,space,lines in sources():
        group = [[label,name,space,*r] for r in score(lines)]
        data.extend(group)
        print(label,name,space,group[0][3],group[0][13:],
              [(r[5],r[6],r[10]) for r in group if r[5] in ("qokeey","qokeedy") or r[10]==r[14]])
    with (grid.ROOT/"meaning/star-neal.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section source spaces size rank word uses places twice thrice hits expected more ten most total peak".split())
        wr.writerows(data)
    print(len(data))
