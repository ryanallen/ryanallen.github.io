"""Guess the word after an opening occurrence from chapters in other groups."""
from collections import Counter,defaultdict
import csv
import importlib
import numpy as np
import grid
import formula

apart = importlib.import_module("plant-letter-apart")
headings = importlib.import_module("plant-four-headings")


def cases():
    prose = [ws[:40] for _,ws in headings.text() if len(ws)>=40]
    yield "Prose",0,prose[:60]
    yield "Longer",0,prose[:72]
    verse = [[w for line in e["lines"] for w in line] for e in formula.macer_entries()]
    yield "Verse",0,[ws[:40] for ws in verse if len(ws)>=40][:60]
    real = importlib.import_module("plant-letter-settings").copies()
    names = real["ZL"][1]
    valid = [p for p in real["ZL"][0] if min(len(d[p]) for d,_ in real.values())>=40]
    counts = Counter(names[p] for p in valid)
    ids = [p for s in sorted(counts) if counts[s]==4 for p in valid if names[p]==s]
    assert len(ids)==60
    for src,seed,pages,_ in apart.cases(range(832000,833200,100)):
        yield src,seed,[pages[p][:40] for p in ids]


def measure(entries):
    n = len(entries)
    words = sorted(set(w for ws in entries for w in ws))
    ix = {w:i for i,w in enumerate(words)}
    values = np.array([[ix[w] for w in ws[1:]] for ws in entries])
    groups = np.arange(n)//4
    order = np.vstack((np.arange(n),np.random.default_rng(832).random((499,n)).argsort(axis=1)))
    leaders = defaultdict(list)
    for i,ws in enumerate(entries):
        for w,j in {w:ws.index(w) for w in ws[:-1]}.items():
            leaders[w].append((i,j))
    counts = np.array([np.bincount(row,minlength=len(words)) for row in values])
    total = counts.sum(axis=0)
    base = np.empty(order.shape,dtype=int)
    for i in range(0,n,4):
        leftover = total-counts[order[:,i:i+4]].sum(axis=1)
        base[:,i:i+4] = np.argmax(leftover,axis=1)[:,None]
    data = []
    for w,places in sorted(leaders.items()):
        if len(places)<8 or len({i//4 for i,j in places})<4:
            continue
        p,j = np.array(places).T
        y = values[order[:,p],j]
        k = groups[p]
        hit = np.zeros(len(order),int)
        for group in np.unique(k):
            other = np.sort(y[:,k!=group],axis=1)
            reps = (other[:,:,None]==other[:,None,:]).sum(axis=2)
            top = other[np.arange(len(order)),reps.argmax(axis=1)]
            hit += (y[:,k==group]==top[:,None]).sum(axis=1)
        naive = (y==base[:,p]).sum(axis=1)
        best = np.bincount(y[0]).argmax()
        data.append(([w,len(places),len(np.unique(k)),words[best],int((y[0]==best).sum()),
                     int(hit[0]),int(naive[0])],hit-naive))
    high = np.max([v for _,v in data],axis=0)
    for row,v in data:
        yield [*row,int(v[0]),int((v[1:]>=v[0]).sum()),int((high[1:]>=v[0]).sum())]


def rows():
    for src,seed,entries in cases():
        for row in measure(entries):
            yield [src,seed,*row]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-word-after.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial word pages groups next uses right common gain same any".split())
        wr.writerows(data)
    for src in ("Prose","Longer","Verse","ZL","IT","RF"):
        group = sorted([r for r in data if r[0]==src],key=lambda r:-r[9])
        for r in group:
            if r in group[:3] or r[2]=="accipe":
                print(*r,len({(s[0],s[1]) for s in data if s[1] and s[9]>=r[9]}))
