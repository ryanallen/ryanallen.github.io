"""Put initial letters on words from the same made-up page.

    python tools/joins-stick.py sources/corpora SCRATCH

Use the full default books written by joins-fresh.py.
"""
from collections import Counter
from statistics import median,mean
import csv
import grid
import random
from pathlib import Path
import importlib
import sys

fresh=importlib.import_module("joins-fresh")
jp=fresh.jp


def variants(data,seed):
    text,heads=data
    rng=random.Random(seed+70000)
    choices={}
    for l,(prev,w,cont) in heads.items():
        if cont and w.isalpha() and len(w)>1 and w[0] in "kt":
            body=text[l.split(".")[0]]
            pool=[v for v in body.elements() if len(v)==len(w)-1]
            if pool:
                choices[l]=(rng.random(),w[0]+rng.choice(pool))
    for pct in (0,25,50,100):
        selected=Counter()
        updated=heads.copy()
        for l,(chance,new) in choices.items():
            prev,w,cont=heads[l]
            assert len(new)==len(w) and w[0]==new[0]
            if chance<pct/100:
                updated[l]=(prev,new,cont)
                selected[w[0]]+=1
        yield pct,selected,(text,updated)


def alternatives(data,seed):
    for pct,selected,sample in variants(data,seed):
        yield pct,selected,list(jp.select(sample,sample[1]))


def measure(items,letter):
    part=[s for s in items if s[1][0]==letter]
    r=random.Random(288)
    counts=[]
    rates=[]
    for trial in range(1000):
        used=set()
        words=set()
        d=0
        for p,w,hit,delta in r.sample(part,len(part)):
            key=(jp.both.meta[p][0],w)
            if p in used or key in words:
                continue
            used.add(p)
            words.add(key)
            d+=delta
        counts.append(round(d,7))
        if used:
            rates.append(100*d/len(used))
    return [round(median(counts),4),round(median(rates),4) if rates else "None"]


def main():
    folder=Path(sys.argv[2])
    prior={(r["text"],r["letter"]):float(r["middle"]) for r in grid.read_tsv(grid.ROOT/"meaning/joins-fresh.tsv")
           if r["section"]=="Plants"}
    target={}
    for tag,raw in [("ZL",grid.read_voynich()),("IT",jp.readers.read("IT2a-n.txt",jp.plants)),
                    ("RF",jp.readers.read("RF1b-e.txt",jp.plants))]:
        data=jp.prepare(raw)
        if tag=="ZL":
            ref=data[1]
        items=list(jp.select(data,ref))
        for letter in "tk":
            target[tag,letter]=measure(items,letter)
    print(target)
    rows=[]
    for seed in fresh.seeds:
        data=jp.prepare(jp.both.made(fresh.book(folder,seed)))
        for pct,selected,items in alternatives(data,seed):
            for letter in "tk":
                score=measure(items,letter)
                if not pct:
                    assert score[0]==prior[str(seed),letter]
                rows.append([seed,pct,letter,selected[letter],*score])
    for pct in (0,25,50,100):
        for letter in "tk":
            part=[r for r in rows if r[1]==pct and r[2]==letter and r[-1]!="None"]
            print(pct,letter,len(part),round(mean(r[3] for r in part),1),
                  [[sum(r[4+i]>=target[tag,letter][i] for r in part) for i in (0,1)] for tag in ["ZL","IT","RF"]])
        for tag in ["ZL","IT","RF"]:
            joint=sum(all(r[4]>=target[tag,r[2]][0] for r in rows if r[0]==s and r[1]==pct) for s in fresh.seeds)
            print(tag,joint)
    with (grid.ROOT/"meaning/joins-stick.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book chance sign chosen extra rate".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
