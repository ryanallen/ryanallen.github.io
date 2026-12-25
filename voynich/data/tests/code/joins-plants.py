"""Try other selections of openings on plant pages.

    python tools/joins-plants.py sources/corpora SCRATCH
"""
from collections import Counter,defaultdict
from statistics import mean,median
from pathlib import Path
import csv
import sys
import grid
import importlib
import random

both=importlib.import_module("joins-both")
readers=importlib.import_module("labels-readers")
plants={k for k,(h,s) in both.meta.items() if s=="H"}


def prepare(raw):
    pages=defaultdict(list)
    for r in raw:
        if r["page"] in plants and r["unit"]=="P" and not r["sequence"]:
            pages[r["page"]].append((r,grid.words_of(r["body"],False)))
    text={}
    heads={}
    for p,lines in sorted(pages.items()):
        text[p]=Counter(w for r,ws in lines for w in ws[1:] if w.isalpha())
        for (prev,ws),(r,words) in zip(lines,lines[1:]):
            if words and ws:
                heads[r["locus"]]=(prev["locus"],words[0],not prev["end"] and not r["start"])
    return text,heads


def select(sample,base,shared=None):
    text,heads=sample
    for loc,(prev,w,cont) in heads.items():
        if loc not in base or not base[loc][2] or base[loc][0]!=prev:
            continue
        if shared is not None and loc not in shared:
            continue
        if len(w)<2 or not w.isalpha() or w[0] not in "tk":
            continue
        p=loc.split(".")[0]
        body=text[p]
        # All traded words have the same length. Swapping one cannot change
        # how many body words are one letter shorter.
        options=[v for v in body.elements() if v[0]==w[0] and len(v)==len(w)]
        if not options:
            continue
        rates=[int(v[1:] in body) for v in [w,*options]]
        yield p,w,rates[0],rates[0]-mean(rates)


def run(name,mode,items):
    rows=[]
    for letter in "tk":
        part=[s for s in items if s[1][0]==letter]
        rng=random.Random(288)
        times=[]
        for j in range(1000):
            pages=set()
            seen=set()
            hits=0
            extra=0
            for p,w,k,d in rng.sample(part,len(part)):
                key=(both.meta[p][0],w)
                if p in pages or key in seen:
                    continue
                pages.add(p)
                seen.add(key)
                hits+=k
                extra+=d
            times.append((len(pages),hits,round(extra,7)))
        sizes,positive,score=zip(*times)
        rows.append([name,mode,letter,len(part),min(sizes),max(sizes),median(positive),
                     round(min(score),4),round(median(score),4),round(max(score),4),sum(x>0 for x in score)])
    return rows


def main():
    copies=[prepare(grid.read_voynich()),*[prepare(readers.read(f,plants)) for f in ("IT2a-n.txt","RF1b-e.txt")]]
    zl,it,rf=[s[1] for s in copies]
    same={l for l in zl if l in it and l in rf and zl[l]==it[l] and rf[l][:2]==zl[l][:2]}
    rows=[]
    for name,part in zip(("ZL","IT","RF"),copies):
        for label,keep in [("All",None),("Agree",same)]:
            rows+=run(name,label,list(select(part,zl,keep)))
    print(*rows,sep="\n")
    folder=Path(sys.argv[2]).resolve()
    for j,r in enumerate(grid.read_tsv(grid.ROOT/"meaning/whole-books.tsv")):
        if j%4 not in (0,3):
            continue
        path=folder/f"overlap-{r['seed']}-{j%4}.txt"
        page=prepare(both.made(path))
        name=("Usual " if j%4==0 else "Another ")+r["seed"]
        for label,keep in [("All",None),("Same lines",same)]:
            rows+=run(name,label,list(select(page,page[1],keep)))
    for r in rows[:4]:
        f=[v for v in rows[12:] if v[2]==r[2] and (v[1]=="All")== (r[1]=="All") and v[4]>0]
        print(r[1:3],len(f),sum(v[8]>=r[8] for v in f))
    with (grid.ROOT/"meaning/joins-plants.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text mode sign eligible least most hits low middle high positive".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
