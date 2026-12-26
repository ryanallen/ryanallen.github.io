"""Check the right neighbor after removing repeats and preserving its first letter."""
from collections import Counter,defaultdict
import csv
import importlib
from math import log2
from random import Random

import grid

prior = importlib.import_module("star-okee-next")
once = prior.made.prior.once


def sheet_scores(events,values,j):
    seen = defaultdict(Counter)
    hits = defaultdict(Counter)
    for e,y in zip(events,values,strict=True):
        for group in (e[0],e[0][0]):
            for x in ("",e[j]):
                seen[group][x] += 1
                hits[group][x] += y
    for s in sorted(k for k in seen if len(k)>1):
        group = s[0]
        p = (hits[group][""]-hits[s][""]+.5)/(seen[group][""]-seen[s][""]+1)
        bits = 0.
        for x,n in seen[s].items():
            if not x or seen[group][x]==n:
                continue
            a = hits[s][x]
            q = (hits[group][x]-a+20*p)/(seen[group][x]-n+20)
            bits += a*log2(q/p)+(n-a)*log2((1-q)/(1-p))
        yield bits/seen[s][""]


def mixes(events,rng,reps):
    groups = defaultdict(list)
    y = [e[2] for e in events]
    for i,e in enumerate(events):
        groups[e[0],e[1],e[4]].append(i)
    varied = [g for g in groups.values() if len({y[i] for i in g})==2]
    total = sum(map(len,varied))
    observed = prior.gain(events,y,6)
    hit = 0
    for _ in range(reps):
        mixed = y.copy()
        for g in varied:
            vals = [y[i] for i in g]
            rng.shuffle(vals)
            for i,v in zip(g,vals,strict=True):
                mixed[i] = v
        hit += prior.gain(events,mixed,6)>=observed
    return total,hit if reps else -1


def samples():
    t,_,_ = prior.made.warm.long.layout()
    sheets = {p[0]:p[1] for p in t["pages"] if p[2]=="B" and p[4] in ("biological","stars")}
    data = {(label,name,space):pages for label,name,space,mode,pages in once.samples() if mode=="Plain"}
    for label,name,space in data:
        if label=="Baths":
            pages = data[label,name,space]|data["Stars",name,space]
            yield name,space,list(prior.places({p:pages[p] for p in sheets},sheets))


def filtered(events,rule):
    if rule=="All":
        return events
    return [e for e in events if e[1]+"y" not in e[5:7] and (rule=="Apart" or e[1]!="okee")]


def rows():
    rng = Random(764)
    for name,space,events in samples():
        for rule in ("All","Apart","Omit"):
            use = filtered(events,rule)
            y = [e[2] for e in use]
            first,whole = (prior.gain(use,y,j) for j in (4,6))
            if (name,space,rule)==("ZL","Closed","All"):
                assert (len(use),first,whole)==(754,.006900532,.014444222)
            by = list(sheet_scores(use,y,6))
            assert len(by)==8
            reps = 999 if name in ("ZL","IT") and space=="Closed" and rule=="Apart" else 0
            varied,hit = mixes(use,rng,reps)
            yield [name,space,rule,len(use),sum(y),first,whole,round(whole-first,9),sum(x>0 for x in by),
                   varied,reps,hit,*[round(x,9) for x in by]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-readers.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule words longer first whole gap better varied reps hit m1 m2 m4 m5 t1 t2 t5 t6".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        print(*r[:12])
        if r[:3]==["ZL","Closed","Apart"]:
            print(*r[12:])
