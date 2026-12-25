"""Check a fixed five-pixel agreement rule on two more lines per scan.

    python tools/room-agree.py sources/corpora

Use the same strips and separate ruler as room-ruler.py.
"""
from collections import defaultdict
import csv
import grid
import importlib
import random
from statistics import median

ruler=importlib.import_module("room-ruler")
m=ruler.m
gb=ruler.gb
calls=[443,414,409,517,363,485,420,431,466,389,401,388,462,404,None,None,545,458,383,405,485,442,406,311,496,429,426,443,408,442,481,430,428,457,None,331,376,393,432,419,430,491,458,421,357,349,389,406,435,470,435,458,282,376,398,366,407,334,391,390,493,394]


def sample():
    old={l for k,l,x,y,v in ruler.sample() if k!="Drawn"}
    keys=m.ink.selected()&gb.allowed
    assert len(keys)==31
    coords=m.ink.b.boxes(keys)
    rng=random.Random(319)
    deck=[]
    for k in sorted(keys):
        ends,width=m.ink.rows(k,coords[k])
        rail=round(median(x for l,x,y in ends))
        for l,_,y in rng.sample([v for v in ends if v[0] not in old and v[0] not in m.marks.observations],2):
            deck.append([k,l,rail-rng.randint(340,460),round(y)-76,"New"])
    rng.shuffle(deck)
    return deck


def main():
    deck=sample()
    assert len(deck)==len(calls)==62
    raw={r["line"]:r for r in grid.read_tsv(grid.ROOT/"meaning/room-ink.tsv")}
    cl={r["line"]:r for r in grid.read_tsv(grid.ROOT/"meaning/room-cluster.tsv")}
    pairs=defaultdict(list)
    for k,l,x,y,_ in deck:
        pairs[k].append(l)
    result=[]
    for i,((k,l,x,y,_),answer) in enumerate(zip(deck,calls),1):
        other,=[t for t in pairs[k] if t!=l]
        a,b=raw[l]["dark"],cl[l]["found"]
        ok="Missing" if "Missing" in (a,b) else "Yes" if abs(int(a)-int(b))<=5 else "No"
        def miss(z):
            return abs(int(z)-x-answer) if z!="Missing" and answer is not None else "-"
        result.append([i,k,l,x,y,answer if answer is not None else "Unclear",ok,
                       miss(raw[l]["box"]),miss(a),miss(b),miss(cl[other]["found"])])
    for label in ("All","Yes","No","Missing"):
        rows=[r for r in result if label=="All" or r[6]==label]
        print(label,len(rows),sum(r[5]=="Unclear" for r in rows))
        for j in range(7,11):
            vals=[r[j] for r in rows if r[j]!="-"]
            if vals:
                print(j,len(vals),median(vals),sum(v<=5 for v in vals),sum(v>35 for v in vals))
    print("Large",[(r[0],r[2],r[7:]) for r in result if r[6]=="Yes" and r[9]!="-" and r[9]>35])
    with (grid.ROOT/"meaning/room-agree.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("card page line left top call agree box dark group other".split())
        w.writerows(result)
    print(len(result))


if __name__=="__main__":
    main()
