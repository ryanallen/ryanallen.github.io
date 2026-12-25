"""Move the locator both ways and use the same lines for the shifted comparison.

    python tools/room-move.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
from statistics import mean
import numpy as np
from unittest.mock import patch

slots=importlib.import_module("room-slots")


def shifted(k,coord,ref):
    raw=slots.view
    offsets=(-.25,0,.25)
    def triple(img,x,y,width,threshold):
        return tuple(raw(img,x+offset*width,y,width,threshold) for offset in offsets)
    groups=defaultdict(dict)
    with patch.object(slots,"view",triple):
        for page,loc,level,shift,width,box,prior,a,b in slots.scan(k,coord):
            old=ref[loc,level,shift]
            assert tuple("Missing" if x is None else str(x) for x in (a[1],b[1]))==old
            for j,label in enumerate(("Left","Middle","Right")):
                groups[loc,level,label][shift]=(a[j],b[j])
    for (loc,level,label),data in groups.items():
        box,prev=ref[loc,0,0]
        yield [k,loc,level,label,box,prev,*("Missing" if v is None else v for i in (0,1) for v in data[i])]


def report(rows):
    for level in (25,15):
        for side in ("Middle","Left","Right"):
            allrows=[r for r in rows if r[2:4]==[level,side]]
            readable=[r for r in allrows if "Missing" not in r[6:8]]
            touching=[r for r in readable if r[4]<=0]
            paired=[r for r in readable if "Missing" not in r]
            groups=defaultdict(list)
            for p,l,_,_,_,_,a,b,c,d in paired:
                groups[p].append((a-b)-(c-d))
            diffs=np.array([mean(v) for v in groups.values()])
            rng=np.random.default_rng(314)
            draws=rng.choice([1,-1],size=(10000,len(diffs)))@diffs
            print(level,side,len(readable),round(mean(r[6]-r[7] for r in readable),3),
                  len(touching),sum(r[6]>0 for r in touching),len(paired),
                  [round(mean(r[i]-r[i+1] for r in paired),3) for i in (6,8)],
                  len(diffs),round(mean(diffs),3),int(sum(diffs<0)),int(sum(draws<=diffs.sum()+1e-8)))


def main():
    ref={}
    for r in grid.read_tsv(grid.ROOT/"meaning/room-slots.tsv"):
        if r["page"].startswith("f"):
            ref[r["line"],int(r["threshold"]),int(r["below"])]=r["last"],r["prior"]
            ref[r["line"],0,0]=int(r["box"]),int(r["previous"])
    keys=slots.ink.selected()&slots.gb.allowed
    coord=slots.ink.b.boxes(keys)
    rows=[r for k in sorted(keys) for r in shifted(k,coord[k],ref)]
    report(rows)
    with (grid.ROOT/"meaning/room-move.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line level center box earlier last prior down before".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
