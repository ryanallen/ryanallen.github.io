"""Find candidates from the words only before looking up their recorded sources.

    python tools/maker-whole.py sources/corpora SCRATCH

Run maker-overlap.py first.
"""
from collections import Counter
import csv
import importlib
import json
from pathlib import Path
import sys

over=importlib.import_module("maker-overlap")
grid=over.grid


def inspect(k,raw,stats):
    prev=None
    for j,(locus,words,sources) in enumerate(raw):
        b,bi=over.line(k,locus,words)
        if not b:
            continue
        if prev:
            i,upper,a,ai=prev
            linked={z:t for z,r,t,why in sources if r==i}
            for x,y in over.matches(a,b):
                if abs(x-y)>1:
                    continue
                pieces=set()
                for d in range(6):
                    t,r=ai[x+d]
                    z,s=bi[y+d]
                    if r!=s or upper[t]!=words[z]:
                        break
                    pieces.add((t,z))
                else:
                    direct=all(linked.get(z)==t for t,z in pieces)
                    shifted=len(upper)>1 and all(z in linked and (linked[z]+1)%len(upper)==t for t,z in pieces)
                    for group in ("All","One word" if len(pieces)==1 else "More than one"):
                        stats[group]["matches"]+=1
                        stats[group]["true"]+=direct
                        stats[group]["moved"]+=shifted
        prev=j,words,b,bi


def main():
    folder=Path(sys.argv[2]).resolve()
    old={(r["seed"],r["version"]):r for r in grid.read_tsv(grid.ROOT/"meaning/maker-reach.tsv")
         if r["kind"]=="Lined up"}
    rows=[]
    for j,r in enumerate(grid.read_tsv(grid.ROOT/"meaning/maker-pair.tsv")):
        path=folder/f"overlap-{r['seed']}-{j%4}.txt.json"
        raw=json.loads(path.read_text(encoding="utf8"))
        stats={k:Counter() for k in ("All","One word","More than one")}
        for k,lines in raw["organ"]:
            inspect(k,lines,stats)
        assert stats["All"]["true"]==int(old[r["seed"],r["version"]]["entire"])
        for tag,c in stats.items():
            rows.append([r["seed"],r["version"],tag,c["matches"],c["true"],c["moved"]])
    for name in over.pair.options:
        for tag in stats:
            part=[r[3:] for r in rows if r[1]==name and r[2]==tag]
            print(name,tag,list(map(sum,zip(*part))))
    with (grid.ROOT/"meaning/maker-whole.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("seed version kind matches copies shifted".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
