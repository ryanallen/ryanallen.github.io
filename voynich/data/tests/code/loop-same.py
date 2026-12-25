"""Check where both readings give the same alternate tall letter.

    python tools/loop-same.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
import grid

lr=importlib.import_module("loop-readings")
rs=importlib.import_module("rs-same")


def sample():
    zl=lr.read(grid.read_voynich())
    keys=lr.rs.readers.t.DEV
    it,rf=[lr.read(lr.rs.readers.read(f,keys)) for f in ("IT2a-n.txt","RF1b-e.txt")]
    other={(l,i,j):(s,v) for l,i,j,_,_,s,_,v in lr.compare(zl,rf)}
    for l,i,j,w,y,s,u,v in lr.compare(zl,it):
        if (l,i,j) in other:
            t,z=other[l,i,j]
            yield l,i,j,u,v,z,s and t


def main():
    sites=list(sample())
    out=[]
    rng=random.Random(274)
    for strict in (False,True):
        for pair in ("tk","pf"):
            for initial in [pair,*pair]:
                groups=defaultdict(list)
                cases=[]
                for loc,i,j,u,v,w,ok in sites:
                    if strict and not ok:
                        continue
                    if u in initial and v in pair and w in pair:
                        groups[loc.split(".")[0],u].append((u!=v,u!=w))
                        if u!=v==w:
                            cases.append(f"{loc}/{i}/{j}")
                score=rs.run(initial,groups,rng)
                out.append(["Agree" if strict else "Any",pair,*score," ".join(cases) or "None"])
                print(*out[-1][:-1])
                if len(initial)==2:
                    print(cases)
    with (grid.ROOT/"meaning/loop-same.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("neighbors pair original sites it rf shared average high cases".split())
        w.writerows(out)


if __name__=="__main__":
    main()
