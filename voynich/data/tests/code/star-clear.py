"""Count same-line agreements in three-page groups without a minimum stretch."""
from collections import defaultdict
import csv
import importlib
from itertools import combinations
import random

import grid

base = importlib.import_module("star-set-aside")


def prepare():
    sheets,_ = base.setup()
    t,w,_ = base.sites.other.around.warm.long.layout()
    gaps = base.sites.other.around.check.marks(t,w)
    names = {l:p[0] for p,ls in zip(t["pages"],t["lines"],strict=True) if p[0] in sheets
             for n,_,_,_,l in ls if (p[0],l) not in gaps}
    readings = [d for _,_,d in base.sites.readings.copies(set(names))]
    assert len(names)==684 and len(readings)==6
    seen,clear = defaultdict(list),defaultdict(list)
    for i,l in enumerate(sorted(names)):
        words = [{w for w in d.get(l,[]) if w.isalpha()} for d in readings]
        for w in set.union(*words):
            seen[w].append(i)
        for w in set.intersection(*words):
            clear[w].append(i)
    items = [(w,clear[w],seen[w]) for w in sorted(clear) if len(clear[w])>=2]
    return sheets,[names[l] for l in sorted(names)],items


def rows():
    sheets,labels,items = prepare()
    target = tuple(sorted(p for p,s in sheets.items() if s=="T2"))
    triples = list(combinations(sorted(sheets),3))
    together = [g for g in triples if len({sheets[p] for p in g})==1]
    assert len(together)==10
    def score(pages,seed):
        scores = {g:[0,0] for g in triples}
        here = []
        for word,firm,seen in items:
            certain = {pages[i] for i in firm}
            if len(certain)<2:
                continue
            allpages = {pages[i] for i in seen}
            if len(allpages)>3:
                continue
            across = int(len({p[:-1] for p in certain})>=2)
            matches = ([tuple(sorted(allpages))] if len(allpages)==3 else
                       [tuple(sorted(allpages|{p})) for p in sheets if p not in allpages])
            for g in matches:
                scores[g][0] += 1
                scores[g][1] += across
                if g==target and seed==0:
                    here.append(word)
        return ["Mixed" if seed else "Book",seed,*scores[target],
                *[max(scores[g][i] for g in group) for group in (together,triples) for i in (0,1)],
                sum(scores[g][0]>=scores[target][0] for g in triples)," ".join(here) or "-"]
    yield score(labels,0)
    for seed in range(690000,690999):
        pages = labels[:]
        random.Random(seed).shuffle(pages)
        yield score(pages,seed)


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-clear.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind seed t2 both top across high cross rank words".split())
        wr.writerows(data)
    print(data[0])
    print([sum(r[i]>=data[0][2+i%2] for r in data[1:]) for i in range(2,8)])
