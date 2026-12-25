"""Look for the shorter word on other plant pages in the same hand.

    python tools/joins-partner.py sources/corpora SCRATCH
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from math import comb
from pathlib import Path
from statistics import mean,median
import sys

stick=importlib.import_module("joins-stick")
jp=stick.jp
groups={r["page"]:(r["hand"],r["currier"]) for r in grid.read_voynich() if r["page"] in jp.plants}


def probability(n,k,m):
    return 1-comb(n-k,m)/comb(n,m)


def compare(tag,pct,data,base):
    text,heads=data
    sizes={p:Counter(len(w) for w in body.elements()) for p,body in text.items()}
    answers=defaultdict(list)
    for loc,(prev,w,cont) in heads.items():
        if loc not in base or base[loc][0]!=prev or not base[loc][2]:
            continue
        if len(w)<2 or w[0] not in "tk" or not w.isalpha():
            continue
        p=loc.partition(".")[0]
        short=w[1:]
        size=len(short)
        n=sizes[p][size]
        trade=any(len(v)==len(w) and v[0]==w[0] for v in text[p])
        peers=[q for q in sizes if q!=p and groups[p]==groups[q] and sizes[q][size]]
        dist=min((abs(sizes[q][size]-n) for q in peers),default=None)
        for mode in ("Equal","Nearest"):
            pairs=[]
            if n and dist is not None and (mode=="Nearest" or dist==0):
                for q in peers:
                    b=sizes[q][size]
                    if abs(b-n)==dist:
                        take=min(b,n)
                        pairs.append((probability(n,text[p][short],take),
                                      probability(b,text[q][short],take)))
            for scope in (["All","Trade"] if trade else ["All","No trade"]):
                answers[mode,scope,w[0]].append(pairs)
    for key,items in sorted(answers.items()):
        scores=[[mean(v) for v in zip(*pairs)] for pairs in items if pairs]
        a,b=[sum(pair[i] for pair in scores) for i in range(2)]
        yield [tag,pct,*key,len(items),len(scores),sum(map(len,items)),round(a,4),round(b,4),
               round(a-b,4),round(100*(a-b)/len(scores),4) if scores else "None"]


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
        if r[0]!="ZL" and r[2]=="Equal":
            continue
        summaries=[]
        for pct in (0,25,50,100):
            rates=[v[-1] for v in rows if v[1]==pct and v[2:5]==r[2:5] and v[-1]!="None"]
            if rates and r[-1]!="None":
                summaries.append((len(rates),round(median(rates),1),sum(x>=r[-1] for x in rates)))
        print(*r,*summaries)
    with (grid.ROOT/"meaning/joins-partner.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book chance match scope sign total used pairs here there extra rate".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
