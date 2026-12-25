"""Compare retained and newly introduced line breaks on the same word sequences.

    python tools/maker-breaks.py sources/corpora SCRATCH

Start with the ordinary odd books in maker-split.py.
"""
from collections import defaultdict
import csv
import importlib
from pathlib import Path
import random
from statistics import mean
import sys
import grid

wrap=importlib.import_module("maker-wrap")
tie=wrap.d.I.J.tie


def paragraphs(path):
    prev=None
    para=[]
    for t in path.read_text(encoding="utf8").splitlines():
        k=t[1:].partition(".")[0]
        assert k in wrap.d.MID.T.DEV
        row,=grid.read_page(k,t,{})
        words=grid.words_of(row["body"],False)
        if not words:
            continue
        if para and (k!=prev or row["start"]):
            yield para
            para=[]
        prev=k
        para.append(words)
        if row["end"]:
            yield para
            para=[]
    if para:
        yield para


def sample(para,percent):
    words=sum(para,[])
    old=set()
    at=0
    for line in para[:-1]:
        at+=len(line)
        old.add(at)
    width=max(sum(wrap.width(w)+1 for w in line) for line in para)-1
    limit=max(1,width*percent//100)
    used=0
    new=set()
    for i,w in enumerate(words):
        cost=wrap.width(w)
        if len(para)>1 and used and used+cost+1>limit:
            new.add(i)
            used=0
        used+=cost+int(used>0)
    if percent==100:
        assert new=={sum(map(len,wrap.wrap(para)[:i])) for i in range(1,len(wrap.wrap(para)))}
    for i,(a,b) in enumerate(zip(words,words[1:]),1):
        yield (a[-1],b[0]),i in old,i in new


def test(seed,source,pct):
    data=defaultdict(list)
    for para in source:
        for pair,old,new in sample(para,pct):
            data["Old break" if old else "Old inside"].append(pair)
            data["New break" if new else "New inside"].append(pair)
            data[{(True,True):"Kept",(False,True):"Introduced",(True,False):"Removed",
                  (False,False):"Always inside"}[old,new]].append(pair)
    rows=[]
    for name,items in sorted(data.items()):
        val=tie(items,random.Random(255))
        rows.append([seed,pct,name,len(items),f"{val:.6f}" if val!="" else "Too few"])
    return rows


def main():
    folder=Path(sys.argv[2]).resolve()
    rows=[]
    for s in range(18400,18412):
        source=list(paragraphs(wrap.spread.split.filename(folder,"Usual",s)))
        for pct in [100,90,80]:
            rows+=test(s,source,pct)
    for k in sorted(set(r[2] for r in rows)):
        print(k,[(p,len(vals),round(mean(vals),4) if vals else None)
                 for p in [100,90,80] for vals in [[float(v) for _,pct,key,n,v in rows
                                                  if key==k and pct==p and v!="Too few"]]])
    with (grid.ROOT/"meaning/maker-breaks.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("seed width kind count link".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
