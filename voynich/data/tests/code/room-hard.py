"""Apply the same five-pixel agreement test to the largest discrepancy per scan.

    python tools/room-hard.py sources/corpora

Use the same separate ruler as room-ruler.py. The selected strips have
already been inspected for what lies near the right margin.
"""
import csv
import cv2
import grid
import importlib
import numpy as np
import random
from statistics import median

m=importlib.import_module("room-cluster")
gb=m.slots.gb
calls=[None,417,393,354,393,347,None,276,365,336,462,367,368,330,414,338,365,306,511,366,402,361,368,252,348,389,480,450,455,414,271]


def sample():
    keys=m.ink.selected()&gb.allowed
    assert len(keys)==31
    coords=m.ink.b.boxes(keys)
    rng=random.Random(320)
    deck=[]
    for k in sorted(keys):
        ends,width=m.ink.rows(k,coords[k])
        rail=round(median(x for l,x,y in ends))
        (l,_,y),=[v for v in ends if v[0] in m.marks.observations]
        deck.append([k,l,rail-rng.randint(340,460),round(y)-76,"Hard"])
    rng.shuffle(deck)
    return deck


def controls():
    for baseline in range(50,151,5):
        mask=np.zeros((200,510),np.uint8)
        for x in range(60,301,20):
            mask[85:120,x:x+6]=1
        cv2.putText(mask,"21",(365,baseline),cv2.FONT_HERSHEY_SIMPLEX,1,1,3)
        g=m.end(mask,100,40)
        counts=mask[87:123].sum(axis=0)
        valid=np.flatnonzero(np.convolve((counts>=5).astype(int),[1,1,1],mode="valid")==3)
        d=int(valid[-1])+2
        yield ["-","Drawn",baseline,"Number","-","-",305,"Yes" if abs(d-g)<=5 else "No","-",abs(305-d),abs(305-g)]


def main():
    deck=sample()
    assert len(deck)==len(calls)
    raw={r["line"]:r for r in grid.read_tsv(grid.ROOT/"meaning/room-ink.tsv")}
    cl={r["line"]:r for r in grid.read_tsv(grid.ROOT/"meaning/room-cluster.tsv")}
    rows=[]
    for i,((k,l,x,y,_),answer) in enumerate(zip(deck,calls),1):
        a,b=raw[l]["dark"],cl[l]["found"]
        ok="Missing" if "Missing" in (a,b) else "Yes" if abs(int(a)-int(b))<=5 else "No"
        def miss(z):
            return abs(int(z)-x-answer) if z!="Missing" and answer is not None else "-"
        rows.append([i,k,l,m.marks.observations[l],x,y,answer if answer is not None else "Unclear",ok,
                     miss(raw[l]["box"]),miss(a),miss(b)])
    drawn=list(controls())
    for label,part in (("Scans",rows),("Numbers",[r for r in rows if r[3]=="Page number"]),("Drawn",drawn)):
        ok=[r for r in part if r[7]=="Yes"]
        used=[r for r in ok if r[10]!="-"]
        print(label,len(part),len(ok),len(used),sum(r[10]<=5 for r in used),sum(r[10]>35 for r in used))
        print([(r[2],r[3],r[8:]) for r in used if r[10]>35])
    print([r for r in rows if r[3]=="Page number"])
    rows.extend(drawn)
    with (grid.ROOT/"meaning/room-hard.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("card page line mark left top call agree box dark group".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
