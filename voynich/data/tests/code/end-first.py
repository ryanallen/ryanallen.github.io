"""Leave the first leaf's front out of the plant sample without replacing it.

    python tools/end-first.py sources/corpora SCRATCH
"""
from collections import defaultdict
import csv
import grid
import importlib
import random
from pathlib import Path
from statistics import median
import sys

end=importlib.import_module("end-alone")
once=importlib.import_module("joins-once")
jp=end.jp
col=end.columns


def compare(tag,source,groups,readings,seed):
    books=col.plants(source,"1")
    ids=[p for p in books if p in groups["1"]]
    assert set(ids)==groups["1"]
    data=end.index(source,groups["1"])
    allpages=jp.prepare(source)
    for omit in (False,True):
        present=set(ids)-({"f1r"} if omit else set())
        lines=[l for l in data if l.partition(".")[0] in present]
        singles=[l for l in lines if end.single(data[l][0])]
        agree=[l for l in singles if all(data[l][0]==x[l][i] for x in readings.values() for i in (0,1))] if tag=="ZL" else singles
        rng=random.Random(seed)
        halves=[[],[]]
        for j,p in enumerate(ids):
            draws=col.trials(books[p],False,rng)
            if p in present:
                halves[j%2]+=draws
        count=sum(map(len,halves))
        marks=[0,0]
        for j in (0,1):
            c=col.blind.count(halves[1-j])
            for x,y in halves[j]:
                for i,(a,b) in enumerate(zip(col.blind.odds(c,x)[2:4],col.blind.odds(c,y)[2:4])):
                    marks[i]+=(a>b)+.5*(a==b)
        text,heads=allpages
        avail={l:v for l,v in heads.items() if not omit or l.partition(".")[0]!="f1r"}
        blocks=once.exchange.groups((text,avail),avail)
        values=[]
        for letter in "tk":
            kept=defaultdict(list)
            for (l,style,length),items in blocks.items():
                if l==letter:
                    for item in items:
                        kept[style,length,item[3]].append(item)
            result=once.measure(kept,text,False)
            values.extend([result[0],result[2],result[3]])
        yield [tag,"Out" if omit else "In",len(lines),len(singles),len(agree),sum(data[l][0]=="s" for l in agree),
               count,*[round(100*m/count,4) for m in marks],*values]


def main():
    folder=Path(sys.argv[2])
    groups,copies=end.materials()
    scores=[r for r in grid.read_tsv(grid.ROOT/"meaning/maker-columns.tsv") if r["order"]=="Original"]
    rows=[]
    for j,r in enumerate(scores):
        if r["text"] not in ("Plant hand 1","Fake hand 1"):
            continue
        tag=r["book"]
        raw=grid.read_voynich() if tag=="ZL" else jp.both.made(end.fresh.book(folder,int(tag)))
        a,b=compare(tag,list(raw),groups,copies,299+j)
        assert a[6:9]==[int(r["cases"]),float(r["separate"]),float(r["pair"])]
        rows.extend([a,b])
    for base in rows[:2]:
        block=[r for r in rows[2:] if r[1]==base[1]]
        print(*base)
        print([(i,median(r[i] for r in block),sum(r[i]>=base[i] for r in block)) for i in (3,4,5,7,8)])
    with (grid.ROOT/"meaning/end-first.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book front lines single agreed s choices separate pair tn t ta kn k ka".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
