"""Shuffle complete opening words, counting every place once.

    python tools/joins-once.py sources/corpora SCRATCH
"""
from collections import defaultdict
import csv
import grid
import importlib
from pathlib import Path
from statistics import median
import random
import sys

exchange=importlib.import_module("joins-exchange")
stick=exchange.stick
jp=exchange.jp


def measure(blocks,text,draw):
    observed=expected=n=change=0
    vary=[]
    for slots in blocks.values():
        size=len(slots)
        n+=size
        matrix=[[int(v in text[p]) for _,_,v,_ in slots] for _,p,_,_ in slots]
        observed+=sum(row[i] for i,row in enumerate(matrix))
        expected+=sum(map(sum,matrix))/size
        change+=sum(len(set(row))>1 for row in matrix)
        if size>1 and any(len(set(row))>1 for row in matrix):
            vary.append(matrix)
    tail="-"
    if draw:
        rng=random.Random(295)
        diffs=[0]*10000
        for matrix in vary:
            nrows=len(matrix)
            now=sum(row[i] for i,row in enumerate(matrix))
            permutation=list(range(nrows))
            for j in range(len(diffs)):
                rng.shuffle(permutation)
                diffs[j]+=sum(matrix[i][v] for i,v in enumerate(permutation))-now
        tail=sum(x>=0 for x in diffs)
    return [n,change,observed,round(expected,5),round(observed-expected,5),
            round(100*(observed-expected)/n,5) if n else "None",tail]


def compare(tag,pct,data,base):
    slots=exchange.groups(data,base)
    for omit in (False,True):
        for split in (False,True):
            for letter in "tk":
                blocks=defaultdict(list)
                for (l,style,length),items in slots.items():
                    if letter!=l:
                        continue
                    for item in items:
                        if omit and item[1] in {"f6r","f93r"}:
                            continue
                        blocks[style,length,split and item[3]].append(item)
                values=measure(blocks,data[0],pct=="Manuscript")
                yield [tag,pct,letter,"Apart" if split else "Together","Two out" if omit else "All",*values]


def main():
    folder=Path(sys.argv[2])
    rows=[]
    for tag,raw in [("ZL",grid.read_voynich()),("IT",jp.readers.read("IT2a-n.txt",jp.plants)),
                    ("RF",jp.readers.read("RF1b-e.txt",jp.plants))]:
        data=jp.prepare(raw)
        if tag=="ZL":
            base=data[1]
        rows.extend(compare(tag,"Manuscript",data,base))
    originals=rows.copy()
    for seed in stick.fresh.seeds:
        data=jp.prepare(jp.both.made(stick.fresh.book(folder,seed)))
        for pct,_,variant in stick.variants(data,seed):
            rows.extend(compare(seed,pct,variant,data[1]))
    for r in originals:
        if r[0]!="ZL" and r[2]=="k":
            continue
        summaries=[]
        for pct in (0,25,50,100):
            part=[v[-2] for v in rows if v[1]==pct and v[2:5]==r[2:5] and v[-2]!="None"]
            if part and r[-2]!="None":
                summaries.append((len(part),round(median(part),1),sum(v>=r[-2] for v in part)))
        print(*r,*summaries)
    with (grid.ROOT/"meaning/joins-once.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book chance sign grouped pages starts variable observed expected extra rate high".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
