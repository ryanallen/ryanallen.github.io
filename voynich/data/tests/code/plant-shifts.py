"""Repeat the search with each reader's own word positions on clear lines."""
import csv
import importlib
import itertools
import random
from collections import Counter

import grid
import numpy as np

same = importlib.import_module("plant-same-lines")


def sources():
    t,w,_ = same.direction.ends.visitor.context()
    sheets = {l:p[1] for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
              for n,_,_,g,l in ls if not g}
    copies = list(same.reading.copies(set(sheets)))
    lines = sorted(set(sheets).intersection(*(set(d) for _,_,d in copies)))
    print("Lines available and in common",len(sheets),len(lines))
    for key,space,data in copies:
        words = {}
        parts = []
        for line in lines:
            for ok,group in itertools.groupby(enumerate(data[line]),lambda iw:iw[1].isalpha()):
                if not ok:
                    continue
                slots = []
                for i,u in group:
                    slots.append((line,i))
                    words[line,i] = u
                if len(slots)>=3:
                    parts.append((sheets[line],slots))
        yield key,space,parts,words


def rows():
    for key,space,parts,fixed in sources():
        for seed in [0,*range(667001,667100)]:
            words = fixed.copy()
            if seed:
                rng = random.Random(seed)
                for s,line in parts:
                    bag = [words[k] for k in line]
                    rng.shuffle(bag)
                    words.update(zip(line,bag,strict=True))
            allruns = same.triples(parts,words)
            runs = [t for t in allruns if len(set(t))==3]
            word,n = same.leader(Counter(w for t in runs for w in t))
            pair,m = same.leader(Counter(" ".join(u) for t in runs for u in (t[:2],t[1:])))
            yield [key,space,seed,sum(len(a)-2 for _,a in parts),len(allruns),len(runs),word,n,pair,m,
                   " / ".join(" ".join(t) for t in runs) or "-"]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-shifts.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed places runs different word n pair m examples".split())
        wr.writerows(data)
    for i in range(0,len(data),100):
        a = np.array([[r[j] for j in (5,7,9)] for r in data[i+1:i+100]])
        print(data[i],a.mean(0).round(4),np.sum(a>=[data[i][j] for j in (5,7,9)],axis=0))
