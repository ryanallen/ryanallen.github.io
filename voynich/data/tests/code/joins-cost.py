"""Count all the first words, including the ones without a trade.

    python tools/joins-cost.py sources/corpora SCRATCH

Use the books produced by joins-fresh.py and scores from joins-stick.py.
"""
import csv
import grid
import importlib
from pathlib import Path
import sys
from statistics import median

stick=importlib.import_module("joins-stick")
jp=stick.jp


def check(name,pct,data,base,passage):
    body,heads=data
    for letter in "tk":
        words=[(loc.partition(".")[0],w) for loc,(prev,w,_) in heads.items()
               if loc in base and base[loc][0]==prev and base[loc][2]
               and w.startswith(letter) and len(w)>1 and w.isalpha()]
        n=len(words)
        short=sum(w[1:] in body[p] for p,w in words)
        whole=sum(w in body[p] for p,w in words)
        kinds=len(set(w for p,w in words))
        rates=[round(100*x/n,3) for x in [short,whole,kinds]]
        yield [name,pct,letter,passage,n,short,whole,kinds,*rates]


def main():
    folder=Path(sys.argv[2])
    rows=[]
    goals={}
    for tag,raw in [("ZL",grid.read_voynich()),("IT",jp.readers.read("IT2a-n.txt",jp.plants)),
                    ("RF",jp.readers.read("RF1b-e.txt",jp.plants))]:
        data=jp.prepare(raw)
        if tag=="ZL":
            base=data[1]
            for letter in "tk":
                goals[letter]=stick.measure(list(jp.select(data,base)),letter)[0]
        rows.extend(check(tag,"Manuscript",data,base,"Manuscript"))
    print(*rows,sep="\n")
    scores={(int(r["book"]),int(r["chance"]),r["sign"]):float(r["extra"])
            for r in grid.read_tsv(grid.ROOT/"meaning/joins-stick.tsv")}
    for seed in stick.fresh.seeds:
        data=jp.prepare(jp.both.made(stick.fresh.book(folder,seed)))
        for pct,_,variant in stick.variants(data,seed):
            won=all(scores[seed,pct,l]>=goals[l] for l in "tk")
            rows.extend(check(seed,pct,variant,data[1],"Yes" if won else "No"))
    for l in "tk":
        real=[r for r in rows[:6] if r[2]==l]
        for pct in (0,25,50,100):
            block=[r for r in rows[6:] if r[1:3]==[pct,l]]
            for part in [block,[r for r in block if r[3]=="Yes"]]:
                if not part:
                    continue
                print(l,pct,len(part),[median(r[i] for r in part) for i in (4,8,9,10)],
                      [(min(r[i] for r in part),max(r[i] for r in part),
                        sum(min(a[i] for a in real)<=r[i]<=max(a[i] for a in real) for r in part))
                       for i in (8,9,10)])
    with (grid.ROOT/"meaning/joins-cost.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book chance sign meets total short whole types srate wrate trate".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
