"""Give shuffled lines the same search over common word pairs."""
from collections import Counter
import csv
import importlib
from itertools import combinations

import grid
import numpy as np

line = importlib.import_module("star-gaps-line")
marked = line.marked


def measure(sheets,pages,pair,drop,n=4999):
    rng = np.random.default_rng(730000)
    labels = sorted(set(sheets.values()))
    rows = [(labels.index(s),a) for p,s in sorted(sheets.items()) for l,_,a in pages[p] if l not in drop]
    freq = Counter(w for _,a in rows for w in a if w!=marked.c)
    top = sorted(freq,key=lambda w:(-freq[w],w))[:20]
    tests = list(combinations(sorted(top),2))
    assert len(tests)==190
    fixed = tests.index(tuple(sorted(pair[:2])))
    counts = np.zeros((len(tests),len(labels),n+1),dtype=np.int16)
    def mask(w):
        return {w,marked.c} if len(pair)==3 and w==marked.b else {w}
    masks = [mask(x)|mask(y) for x,y in tests]
    for s,a in rows:
        words = Counter(a)
        if not any(v>=2 for v in words.values()) and not (len(pair)==3 and marked.c in words and marked.b in words):
            continue
        perm = None
        done = {}
        for j,test in enumerate(masks):
            k = sum(words[w] for w in test)
            if k<3 or k==len(a):
                continue
            sub = frozenset(w for w in test if w in words)
            if sub not in done:
                if perm is None:
                    perm = np.vstack((np.arange(len(a)),np.argsort(rng.random((n,len(a))),axis=1)))
                flags = np.array([w in sub for w in a])
                done[sub] = marked.groups.mark(flags[perm])
            counts[j,s] += done[sub]
    for key,scores in [("Sheet",counts.max(axis=1)),("Total",counts.sum(axis=1))]:
        j = int(np.argmax(scores[:,0]))
        best = scores.max(axis=0)
        base = scores[fixed]
        yield [key,*tests[j],int(base[0]),int(best[0]),n,round(float(base[1:].mean()),6),
               int(np.sum(base[1:]>=base[0])),round(float(best[1:].mean()),6),
               int(np.sum(best[1:]>=base[0])),int(np.sum(best[1:]>=best[0]))]


def rows():
    sheets,_ = marked.groups.prev.omit.fake.aside.setup()
    omit = {r["line"] for r in grid.read_tsv(grid.ROOT/"meaning/star-shared-lines.tsv") if not int(r["strict"])}
    ref = {(r["source"],r["spaces"],r["rule"],r["use"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-gaps-line.tsv")}
    for name,space,kind,pages,pair in line.readings(sheets):
        for mode,drop in [("All",set()),("Omit",omit)]:
            key = name,space,kind,mode
            for r in measure(sheets,pages,pair,drop):
                assert r[3]==int(ref[key]["total" if r[0]=="Total" else "high"])
                yield [*key,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-line-search.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule use measure one two fixed best tries mean matches peak reach win".split())
        wr.writerows(data)
    for r in data:
        if r[1]=="Closed":
            print(*r)
