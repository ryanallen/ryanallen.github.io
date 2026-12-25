"""Exchange whole first words between working plant pages.

    python tools/joins-exchange.py sources/corpora SCRATCH
"""
from collections import defaultdict
import csv
import grid
import importlib
from itertools import combinations
from pathlib import Path
from statistics import median
import sys

partner=importlib.import_module("joins-partner")
stick=partner.stick
jp=partner.jp


def groups(data,base):
    text,heads=data
    slots=defaultdict(list)
    for loc,(prev,w,cont) in heads.items():
        if loc not in base or base[loc][0]!=prev or not base[loc][2]:
            continue
        if len(w)<2 or w[0] not in "tk" or not w.isalpha():
            continue
        p=loc.partition(".")[0]
        trade=any(v[0]==w[0] and len(v)==len(w) for v in text[p])
        slots[w[0],partner.groups[p],len(w)].append((loc,p,w[1:],trade))
    return slots


def swaps(data,base):
    text,_=data
    for (l,_,_),items in groups(data,base).items():
        for (loc,p,w,t),(alt,q,v,u) in combinations(items,2):
            if p==q or v==w:
                continue
            here=(w in text[p])+(v in text[q])
            away=(w in text[q])+(v in text[p])
            yield l,loc,alt,w,v,t,u,here,away


def compare(tag,pct,data,base):
    pairs=list(swaps(data,base))
    for letter in "tk":
        for mode in ("Both","Neither","One","Any"):
            part=[row for row in pairs if row[0]==letter and
                  (mode=="Any" or mode==["Neither","One","Both"][sum(row[5:7])])]
            places=set(k for r in part for k in r[1:3])
            pages=set(k.partition(".")[0] for k in places)
            original=sum(r[-2] for r in part)
            after=sum(r[-1] for r in part)
            more=sum(r[-2]>r[-1] for r in part)
            fewer=sum(r[-2]<r[-1] for r in part)
            n=len(part)
            yield [tag,pct,letter,mode,len(pages),len(places),n,original,after,more,n-more-fewer,fewer,
                   round(100*(original-after)/(2*n),4) if n else "None"]


def main():
    folder=Path(sys.argv[2])
    rows=[]
    for tag,raw in [("ZL",grid.read_voynich()),("IT",jp.readers.read("IT2a-n.txt",jp.plants)),
                    ("RF",jp.readers.read("RF1b-e.txt",jp.plants))]:
        data=jp.prepare(raw)
        if tag=="ZL":
            base=data[1]
            print([r for r in swaps(data,base) if r[5] and r[6]])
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
            part=[v[-1] for v in rows if v[1]==pct and v[2:4]==r[2:4] and v[-1]!="None"]
            if part and r[-1]!="None":
                summaries.append((len(part),round(median(part),1),sum(v>=r[-1] for v in part)))
        print(*r,*summaries)
    with (grid.ROOT/"meaning/joins-exchange.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book chance sign mode pages lines pairs original swapped more same fewer rate".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
