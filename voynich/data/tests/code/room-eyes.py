"""Compare the sizes of neighboring gaps with line order hidden.

    python tools/room-eyes.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import random

slots=importlib.import_module("room-slots")
ink=slots.ink
files=slots.gb.files
manifest=slots.gb.manifest


def sample():
    keys=ink.selected()&slots.gb.allowed
    coords=ink.b.boxes(keys)
    rng=random.Random(312)
    cases=[]
    for p in sorted(keys):
        points=[]
        coord=coords[p]
        loc,parts=rng.choice(list(slots.last.source(p,coord,True)))
        n=len(parts)+1
        for j in (n-1,n-2):
            a,b=coord[loc,j],coord[loc,j+1]
            points.append((round((a[2]+b[1])/2),round((a[3]+b[3])/2)))
        cases.append((p,loc,points))
    for j in range(8):
        a=rng.randrange(12,30)
        b=a+rng.choice([6,10,15])
        cases.append(("Control",str(j+1),[(a,rng.randint(-5,5)),(b,rng.randint(-5,5))]))
    deck=[(i,rng.randrange(2)) for i in range(len(cases))]
    deck+=[(i,1-k) for i,k in rng.sample(deck[:len(keys)],6)]
    rng.shuffle(deck)
    return cases,deck


grades="lrxxxxxrrrllrrrxrlxrlllxxxlrlxxlxrxxrrxxrlrll"


def main():
    cases,deck=sample()
    assert len(deck)==len(grades)
    scores={r["line"]:r for r in grid.read_tsv(grid.ROOT/"meaning/room-slots.tsv")
            if r["threshold"]=="25" and r["below"]=="0"}
    findings=defaultdict(list)
    for j,((i,k),mark) in enumerate(zip(deck,grades),1):
        verdict="Unsure" if mark=="x" else "Last" if (mark=="r")==bool(k) else "Earlier"
        findings[i].append((j,mark,verdict))
    rows=[]
    for i,(p,l,points) in enumerate(cases):
        (a,b),(x,y)=points
        if p=="Control":
            last,prior=a,x
        else:
            last,prior=scores[l]["last"],scores[l]["prior"]
        pick="Missing" if "Missing" in (last,prior) else ("Last" if int(last)<int(prior)
             else "Earlier" if int(last)>int(prior) else "Tie")
        rows.append([p,l,a,b,x,y,last,prior,pick,*findings[i][0],*(
                     findings[i][1] if len(findings[i])>1 else ["-"]*3)])
    print("Checks",[(r[11],r[14]) for r in rows if r[14]!="-"])
    print("Simple",sum(r[11]=="Last" for r in rows if r[0]=="Control"))
    for p in ["Last","Earlier","Unsure"]:
        part=[r for r in rows if r[11]==p and r[0]!="Control"]
        print(p,len(part),[sum(r[8]==t for r in part) for t in ["Last","Earlier","Tie","Missing"]])
    with (grid.ROOT/"meaning/room-eyes.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line x y prevx prevy last prior measure first card pick second again next".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
