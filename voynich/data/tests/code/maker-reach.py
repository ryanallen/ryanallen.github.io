"""How many signs of a repeat are in identical, directly copied words?

    python tools/maker-reach.py sources/corpora SCRATCH

Read the choices saved by maker-overlap.py. Restrict indirect links to this page.
"""
from collections import Counter
import csv
import importlib
import json
from pathlib import Path
import sys

over=importlib.import_module("maker-overlap")
grid=over.grid


def page(key,raw,out):
    parents={}
    previous=None
    for j,(locus,words,src) in enumerate(raw):
        for z,r,t,why in src:
            if r<0:
                continue
            assert (r,t)<(j,z)
            if raw[r][1][t]==words[z]:
                parents[j,z]=(r,t)
        b,bi=over.line(key,locus,words)
        if not b:
            continue
        if previous:
            i,upper,a,ai=previous
            for x,y in over.matches(a,b):
                direct=other=shift=0
                for step in range(6):
                    t,left=ai[x+step]
                    z,right=bi[y+step]
                    if left!=right:
                        continue
                    top,bottom=(i,t),(j,z)
                    src=parents.get(bottom)
                    if src==top:
                        direct+=1
                    elif src and top in parents and parents[top]==src:
                        other+=1
                    if src and src[0]==i and len(upper)>1 and (src[1]+1)%len(upper)==t and upper[t]==words[z]:
                        shift+=1
                for label in (["All","Lined up"] if abs(x-y)<=1 else ["All"]):
                    c=out[label]
                    c["runs"]+=1
                    c["direct"]+=direct>0
                    c["entire"]+=direct==6
                    c["signs"]+=direct
                    c["indirect"]+=other>0
                    c["moved"]+=shift>0
                    c["allmoved"]+=shift==6
        previous=j,words,b,bi


def main():
    folder=Path(sys.argv[2]).resolve()
    rows=[]
    keys="runs direct entire signs indirect moved allmoved".split()
    for j,r in enumerate(grid.read_tsv(grid.ROOT/"meaning/maker-pair.tsv")):
        name=f"overlap-{r['seed']}-{j%4}.txt.json"
        raw=json.loads((folder/name).read_text(encoding="utf8"))
        out={"All":Counter(),"Lined up":Counter()}
        for k,lines in raw["organ"]:
            page(k,lines,out)
        assert out["All"]["runs"]==int(r["repeats"]) and out["Lined up"]["runs"]==int(r["align"])
        for tag,c in out.items():
            rows.append([r["seed"],r["version"],tag,*[c[t] for t in keys]])
    for name in over.pair.options:
        for tag in out:
            part=[r[3:] for r in rows if r[1]==name and r[2]==tag]
            print(name,tag,list(map(sum,zip(*part))),"range",min(r[2] for r in part),max(r[2] for r in part))
    with (grid.ROOT/"meaning/maker-reach.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["seed","version","kind",*keys])
        w.writerows(rows)


if __name__=="__main__":
    main()
