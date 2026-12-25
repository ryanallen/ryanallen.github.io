"""Require the same opportunity to trade on the comparison page.

    python tools/joins-fair.py sources/corpora SCRATCH
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from pathlib import Path
from statistics import mean,median
import sys

partner=importlib.import_module("joins-partner")
stick=partner.stick
jp=partner.jp


def match(data,base):
    text,heads=data
    count={p:Counter(map(len,body.elements())) for p,body in text.items()}
    available={p:{(v[0],len(v)) for v in body} for p,body in text.items()}
    work=defaultdict(list)
    for loc,(prev,w,cont) in heads.items():
        if loc not in base or base[loc][0]!=prev or not base[loc][2]:
            continue
        if len(w)<2 or w[0] not in "tk" or not w.isalpha():
            continue
        p=loc.partition(".")[0]
        short=w[1:]
        n=count[p][len(short)]
        test=(w[0],len(w))
        trade=test in available[p]
        pairs=[]
        if n:
            for q in text:
                if p==q or partner.groups[p]!=partner.groups[q] or (test in available[q])!=trade:
                    continue
                m=count[q][len(short)]
                if not m:
                    continue
                take=min(n,m)
                a=partner.probability(n,text[p][short],take)
                b=partner.probability(m,text[q][short],take)
                pairs.append((q,abs(m-n),a,b))
        work["Trade" if trade else "No trade",w[0]].append((p,pairs))
    return work


def score(items,mode,omit=None):
    here=there=tries=used=0
    for p,pairs in items:
        if p==omit:
            continue
        left=[r for r in pairs if r[0]!=omit]
        if not left:
            continue
        if mode=="Nearest":
            size=min(r[1] for r in left)
            left=[r for r in left if r[1]==size]
        tries+=len(left)
        used+=1
        here+=sum(r[2] for r in left)/len(left)
        there+=sum(r[3] for r in left)/len(left)
    return [used,tries,round(here,4),round(there,4),round(100*(here-there)/used,4) if used else "None"]


def compare(tag,pct,data,base):
    work=match(data,base)
    for (scope,l),items in sorted(work.items()):
        for mode in ("All","Nearest"):
            full=score(items,mode)
            rates=[]
            if scope=="Trade":
                rates=[score(items,mode,p)[-1] for p in sorted(data[0])]
                rates=[r for r in rates if r!="None"]
            yield [tag,pct,scope,l,mode,len(items),*full,min(rates) if rates else "-",max(rates) if rates else "-"]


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
        if r[0]!="ZL" and (r[2]=="No trade" or r[3]=="k"):
            continue
        summaries=[]
        for pct in (0,25,50,100):
            part=[v for v in rows if v[1]==pct and v[2:5]==r[2:5] and v[10]!="None"]
            if part and r[10]!="None":
                summaries.append((len(part),round(median(v[10] for v in part),1),
                                  sum(v[10]>=r[10] for v in part)))
        print(*r,*summaries)
    with (grid.ROOT/"meaning/joins-fair.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book chance scope sign mode total used pairs here there rate least most".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
