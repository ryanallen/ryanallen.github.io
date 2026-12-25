"""Move complete first words in invented books without changing the vocabulary.

    python tools/joins-move.py sources/corpora SCRATCH

Start with the books from joins-fresh.py.
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from pathlib import Path
import random
from statistics import median
import sys

once=importlib.import_module("joins-once")
exchange=once.exchange
stick=once.stick
jp=once.jp
cost=importlib.import_module("joins-cost")


def choose(pairs,limit):
    used=set()
    result=[]
    for row in pairs:
        if len(result)==limit:
            break
        p,q=[k.partition(".")[0] for k in row[1:3]]
        if p in used or q in used:
            continue
        used.update([p,q])
        result.append(row)
    return result


def move(data,chosen):
    text,heads=data
    updated=heads.copy()
    for _,a,b,*rest in chosen:
        prev,w,c=heads[a]
        prior,v,d=heads[b]
        assert w[0]==v[0] and len(w)==len(v) and c and d
        updated[a]=(prev,v,c)
        updated[b]=(prior,w,d)
    assert Counter(v[1] for v in updated.values())==Counter(v[1] for v in heads.values())
    return text,updated


def scores(tag,mode,chosen,data,base):
    n=Counter(r[0] for r in chosen)
    every=list(cost.check(tag,mode,data,base,""))
    slots=exchange.groups(data,base)
    trials=list(jp.select(data,base))
    for line in every:
        l=line[2]
        shuffled=[]
        for split in (False,True):
            blocks=defaultdict(list)
            for (i,style,size),items in slots.items():
                if i==l:
                    for item in items:
                        blocks[style,size,split and item[3]].append(item)
            shuffled.append(once.measure(blocks,data[0],False)[-2])
        trade=stick.measure(trials,l)[1]
        yield [tag,mode,l,n[l],line[4],*line[8:10],*shuffled,trade]


def generate(folder,seed):
    data=jp.prepare(jp.both.made(stick.fresh.book(folder,seed)))
    yield from scores(seed,"Usual",[],data,data[1])
    pairs=list(exchange.swaps(data,data[1]))
    random.Random(seed+296).shuffle(pairs)
    good=choose([r for r in pairs if r[-1]>r[-2]],None)
    random.Random(seed+1296).shuffle(pairs)
    control=choose(pairs,len(good))
    assert len(control)==len(good)
    for label,selected in (("Gain",good),("Random",control)):
        for kind,subset in (("once",selected[:1]),("many",selected)):
            yield from scores(seed,label+" "+kind,subset,move(data,subset),data[1])


def manuscripts():
    for tag,raw in [("ZL",grid.read_voynich()),("IT",jp.readers.read("IT2a-n.txt",jp.plants)),
                    ("RF",jp.readers.read("RF1b-e.txt",jp.plants))]:
        data=jp.prepare(raw)
        if tag=="ZL":
            base=data[1]
        yield from scores(tag,"Manuscript",[],data,base)


def report(rows):
    print(*rows[:6],sep="\n")
    for l in "tk":
        targets=[r for r in rows[:6] if r[2]==l]
        base={r[0]:r for r in rows if r[2]==l and r[1]=="Usual"}
        for mode in ("Usual","Gain once","Random once","Gain many","Random many"):
            group=[r for r in rows if r[1:3]==[mode,l]]
            diffs=[]
            for t in targets:
                d=[]
                for j in range(5,10):
                    shifts=[round(abs(r[j]-t[j])-abs(base[r[0]][j]-t[j]),6) for r in group
                            if "None" not in (r[j],base[r[0]][j])]
                    d.append((sum(v<0 for v in shifts),sum(v>0 for v in shifts)))
                diffs.append(d)
            print(l,mode,sum(r[3] for r in group),
                  [round(median(r[j] for r in group if r[j]!="None"),2) for j in range(5,10)],*diffs)


def run(name,parity):
    folder=Path(sys.argv[2])
    rows=list(manuscripts())
    for seed in stick.fresh.seeds:
        if seed%2==parity:
            rows.extend(generate(folder,seed))
    report(rows)
    with (grid.ROOT/"meaning"/(name+".tsv")).open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book mode sign pairs lines short whole together apart trade".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    run("joins-move",1)
