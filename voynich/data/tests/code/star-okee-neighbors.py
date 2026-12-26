"""Count two exact spellings while changing the rule for their neighbors."""
from collections import Counter
import csv
import importlib
from itertools import groupby
import re

import grid

rank = importlib.import_module("star-okee")
sites = rank.prior.once.sites
pair = ("okeedy","okeey")


def hits(line,mode):
    def ok(w):
        return w.isalpha() or (mode=="Numbered" and bool(re.fullmatch(r"(?:[a-z]|@[0-9]{3})+",w)))
    if mode=="Alone":
        words = Counter(line)
    else:
        words = Counter()
        for keep,g in groupby(line,key=ok):
            a = list(g)
            if keep and len(a)>=3:
                words.update(a)
    return tuple(words[x] for x in pair)


def sample():
    t,w,_ = sites.other.around.warm.long.layout()
    gaps = sites.other.around.check.marks(t,w)
    sheets = {p[0]:p[1] for p in t["pages"] if p[2]=="B" and p[4] in ("biological","stars")}
    names = {l:sheets[p[0]] for p,ls in zip(t["pages"],t["lines"],strict=True) if p[0] in sheets
             for _,_,_,_,l in ls if (p[0],l) not in gaps}
    copies = {source:d for source,space,d in sites.readings.copies(set(names)) if space=="Closed"}
    return names,copies


def rows():
    names,copies = sample()
    ref = {(r["source"],r["sheet"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-okee.tsv")
           if r["start"]=="okee" and r["spaces"]=="Closed"}
    for mode in ("Plain","Numbered","Alone"):
        scores = {s:{l:hits(d.get(l,[]),mode) for l in names} for s,d in copies.items()}
        for source,words in scores.items():
            data = {sheet:{"okee":tuple(sum(v[i] for l,v in words.items() if names[l]==sheet) for i in (0,1))}
                    for sheet in sorted(set(names.values()))}
            wins = rank.wins(data,"okee",{k for k in data if k.startswith("M")})
            for sheet,values in data.items():
                dy,y = values["okee"]
                if mode=="Plain":
                    r = ref[source,sheet]
                    assert (dy,y,wins)==(int(r["dy"]),int(r["y"]),float(r["wins"]))
                lines = [l for l in names if names[l]==sheet and sum(scores["ZL"][l])]
                agree = [l for l in lines if scores["ZL"][l]==scores["IT"][l]]
                diff = [l for l in agree if scores["RF"][l]!=scores["ZL"][l]]
                yield [mode,source,sheet,dy,y,wins,sum(sum(scores["ZL"][l]) for l in lines),
                       sum(sum(scores["ZL"][l]) for l in agree),len(diff),
                       sum(sum(words[l]) for l in diff),sum(l not in copies[source] for l in diff)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-neighbors.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("mode source sheet dy y wins hits agree lines disputed missing".split())
        wr.writerows(data)
    print(len(data))
    for key,g in groupby(data,key=lambda r:r[:2]):
        group = list(g)
        print(*key,group[0][5],*[sum(r[i] for r in group) for i in (3,4,6,7,8,9,10)],
              *(r[2:5] for r in group if r[2] in ("M5","T2")))
