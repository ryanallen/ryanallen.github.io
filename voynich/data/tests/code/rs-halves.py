"""Read the upper and lower strokes separately on the rs-views examples.

    python tools/rs-halves.py sources/corpora

The join is marked in a 291 by 150 card at twice the original scale.
View the upper 55 and lower 34 original pixels at three times scale,
with 34 pixels of scan on either side. Ruler ticks are five pixels.
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from math import comb
import random

views=importlib.import_module("rs-views")
files=views.files
manifest=views.manifest
joins=[(128,70),(80,72),(82,80),(97,61),
       (83,69),(82,80),(111,68),(59,60),
       (60,70),(92,82),(80,72),(69,79),
       (108,51),(61,93),(95,61),(64,70),
       (92,82),(74,85),(97,72),(64,83),
       (87,86),(113,75),(74,85),(74,79),
       (108,51),(134,60),(161,79),(70,85),
       (102,78),(92,85),(73,70),(97,72)]
top="xnwwnwnwnwnxxnnnwwxxwwnnnwwwww"
bottom="uddddxdududddxdxuudddduduuuddd"


def sample():
    chosen,deck=views.sample()
    points={}
    for (_,item),(u,v) in zip(deck,joins):
        p,k,w,i,x,y,kind=item
        points.setdefault(item,(p,k,w,i,x+round((u-145)/2),y+round((v-75)/2),kind))
    cards=list(points.values())
    rng=random.Random(342)
    arrays=[]
    for _ in range(2):
        order=cards+rng.sample(cards,5)
        rng.shuffle(order)
        arrays.append(order)
    return cards,arrays


def probability(rows,index,mark):
    groups=defaultdict(list)
    for row in rows:
        if row[4]=="Compare" and row[index][0]!="x":
            groups[row[0]].append((row[3][-1]=="s",row[index][0]==mark))
    hist=Counter({0:1})
    goal=0
    for values in groups.values():
        n=len(values)
        a=sum(x for x,y in values)
        b=sum(y for x,y in values)
        goal+=sum(x and y for x,y in values)
        dist=Counter()
        for j in range(max(0,b+a-n),min(a,b)+1):
            for k,v in hist.items():
                dist[k+j]+=v*comb(a,j)*comb(n-a,b-j)
        hist=dist
    total=sum(hist.values())
    print(goal,dict(hist),sum(v for k,v in hist.items() if k<=goal)/total,sum(v for k,v in hist.items() if k>=goal)/total)


def main():
    cards,arrays=sample()
    rows=[]
    for card in cards:
        p,k,w,i,x,y,kind=card
        row=[p,k,i,w,kind,x,y]
        for order,marks in zip(arrays,[top,bottom]):
            assert len(order)==len(marks)==30
            ids=[j for j,t in enumerate(order) if t==card]
            row.extend([" / ".join(str(j+1) for j in ids)," / ".join(marks[j] for j in ids)])
        rows.append(row)
    for j,mark in [(8,"w"),(10,"u")]:
        print(Counter((r[3][-1],r[j][0]) for r in rows if r[4]=="Compare"))
        print("Repeat",[(r[j]) for r in rows if len(r[j])>1])
        probability(rows,j,mark)
    print([r for r in rows if r[4]=="Question"])
    with (grid.ROOT/"meaning/rs-halves.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line number word kind x y upper width lower foot".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
