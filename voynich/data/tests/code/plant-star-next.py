"""Do words shared by plants and stars have the same neighbors in both?"""
from collections import Counter
from statistics import mean
import csv
import importlib
import numpy as np
import grid
import texts_all

warm = importlib.import_module("first-warm")


def ids(table):
    plants = [p[0] for p in table["pages"] if p[3]=="1" and p[4]=="herbal"]
    stars = [p[0] for p in table["pages"] if p[1].startswith("T")]
    assert (len(plants),len(stars))==(80,14)
    assert set(plants+stars)<=texts_all.WORKING_PAGES
    return plants,stars


def readings():
    t,_,_ = warm.long.layout()
    groups = ids(t)
    for src in ("ZL","IT","RF"):
        pages = {p:[] for ps in groups for p in ps}
        for r in texts_all.copy(src):
            if r["page"] in pages:
                pages[r["page"]].append(r["w"])
        assert all(pages.values())
        yield src,[[ws for p in ps for ws in pages[p]] for ps in groups]


def variations(lines,ix,n,rng):
    flat = [ix.get(w,0) for ws in lines for w in ws]
    x = np.tile(np.asarray(flat,np.int32),(n+1,1))
    k = 0
    use = []
    for ws in lines:
        groups = {}
        for j,w in enumerate(ws):
            if j and w.isalpha():
                groups.setdefault((ws[j-1].endswith("y"),w.endswith("y")),[]).append(k+j)
            if j and w.isalpha() and ws[j-1].isalpha():
                use.append(k+j-1)
        for g in groups.values():
            if len(g)>1:
                x[1:,g] = x[0,g][rng.random((n,len(g))).argsort(axis=1)]
        k += len(ws)
    return x,np.asarray(use)


def tally(data,n=499):
    rng = np.random.default_rng(849)
    counts = [Counter(w for ws in lines for w in ws if w.isalpha()) for lines in data]
    vocab = sorted(counts[0].keys() | counts[1].keys())
    ix = {w:i+1 for i,w in enumerate(vocab)}
    m = len(ix)+1
    rare = {ix[w] for w in counts[0].keys() & counts[1].keys() if max(c[w] for c in counts)<=3}
    x,y = [variations(lines,ix,n,rng) for lines in data]
    results = {(side,group):[] for side in ("Right","Left") for group in ("All","Rare")}
    for a,b in zip(x[0],y[0]):
        left,right = [(row[j],row[j+1]) for row,j in ((a,x[1]),(b,y[1]))]
        common = set((left[0]*m+left[1]).tolist()) & set((right[0]*m+right[1]).tolist())
        pairs = [divmod(v,m) for v in common]
        doubles = {u for u,v in pairs if u==v}
        for i,side in enumerate(("Right","Left")):
            possible = set(left[i].tolist()) & set(right[i].tolist())
            hits = {p[i] for p in pairs if p[0]!=p[1]}
            for group,keep in (("All",possible),("Rare",possible & rare)):
                results[side,group].append((len(keep),len(keep & hits),len(keep & doubles)))
    return results


def rows():
    for src,data in readings():
        for (side,group),vals in tally(data).items():
            base,hits,doubles = vals[0]
            rates = [100*h/c for c,h,d in vals]
            yield [src,side,group,base,hits,doubles,round(rates[0],5),round(mean(rates[1:]),5),
                   sum(x>=rates[0] for x in rates[1:]),sum(x<=rates[0] for x in rates[1:])]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-next.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source side group eligible hits doubles rate expected high low".split())
        wr.writerows(data)
    for r in data:
        print(*r)
