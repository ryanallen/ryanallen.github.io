"""Separate the contributions of words on the right and their initials."""
from collections import Counter,defaultdict
import csv
import importlib
from math import log2
import re

import grid

readers = importlib.import_module("star-okee-readers")
prior = readers.prior


def samples():
    for name,space,events in readers.samples():
        if space=="Closed":
            yield name,readers.filtered(events,"Apart")
    t,_,_ = prior.made.warm.long.layout()
    sheets = {p[0]:p[1] for p in t["pages"] if p[2]=="B" and p[4] in ("biological","stars")}
    parts = {p:v for _,name,space,mode,d in readers.once.samples()
             if (name,space,mode)==("RF","Closed","Numbered") for p,v in d.items() if p in sheets}
    events = []
    for s,lines in parts.items():
        for line in lines:
            for a,b,c in zip(line,line[1:],line[2:]):
                if b.isalpha() and prior.eligible(b):
                    e, = prior.places({s:[[a,b,c]]},sheets)
                    events.append((*e[:4],re.match(r"@[0-9]{3}|.",c)[0],*e[5:]))
    yield "RF numbers",readers.filtered(events,"Apart")


def parts(events,j):
    seen,hits = defaultdict(Counter),defaultdict(Counter)
    for e in events:
        for g in (e[0],e[0][0]):
            for x in ("",e[j]):
                seen[g][x] += 1
                hits[g][x] += e[2]
    for e in events:
        s,x,y = e[0],e[j],e[2]
        g = s[0]
        p = (hits[g][""]-hits[s][""]+.5)/(seen[g][""]-seen[s][""]+1)
        q = (hits[g][x]-hits[s][x]+20*p)/(seen[g][x]-seen[s][x]+20)
        yield log2(q/p if y else (1-q)/(1-p))


def rows():
    ref = {r["source"]:float(r["whole"]) for r in grid.read_tsv(grid.ROOT/"meaning/star-okee-readers.tsv")
           if r["spaces"]=="Closed" and r["rule"]=="Apart"}
    for name,events in samples():
        a,b = [list(parts(events,j)) for j in (4,6)]
        if name in ref:
            assert round(sum(b)/len(events),9)==ref[name]
        for label,j in (("First",4),("Word",6)):
            totals = Counter(e[j] for e in events)
            groups = defaultdict(list)
            for i,e in enumerate(events):
                key = e[j] if label=="First" or totals[e[j]]>=6 else "Rest"
                groups[key].append(i)
            best = min((x for x in groups if x!="Rest"),key=lambda x:(-sum(b[i] for i in groups[x]),x))
            for x,idx in sorted(groups.items()):
                initial = sum(a[i] for i in idx)
                whole = sum(b[i] for i in idx)
                yield [name,label,x,len(idx),sum(events[i][2] for i in idx),round(initial,8),
                       round(whole,8),round(whole-initial,8),int(x==best)]
            if label=="Word":
                first = events[groups[best][0]][4]
                for k,value in ((6,best),(4,first)):
                    left = [e for e in events if e[k]!=value]
                    y = [e[2] for e in left]
                    initial,whole = [sum(parts(left,col)) for col in (4,6)]
                    yield [name,"Without",value,len(y),sum(y),round(initial,8),round(whole,8),
                           round(whole-initial,8),0]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-which.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source rule next words longer first whole extra top".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[-1] or r[1]=="Without":
            print(*r)
    for s in sorted({r[0] for r in data}):
        words = [r for r in data if r[0]==s and r[1]=="Word"]
        print(s,"extra",max((r for r in words if r[2]!="Rest"),key=lambda r:r[-2]),"total",sum(r[6] for r in words),sum(r[3] for r in words))
