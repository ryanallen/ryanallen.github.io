"""Which of two words on the same page looks wider on the scan?

    python tools/room-views.py sources/corpora

Each view is centered on the box and shown at double size. The shared
half width in scan pixels is half the wider box rounded up plus 33.
The height is 88 scan pixels. The ruler has a tick every ten pixels.
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from math import comb
import random

source=importlib.import_module("room-original")
gb=importlib.import_module("gap-blind")


def sample():
    rng=random.Random(360)
    cards=[]
    for page,hand,unit,scale,items in source.data():
        assert page in gb.allowed
        inside=defaultdict(list)
        for loc,j,w,g,*_ in items:
            if g:
                inside[w].append((loc,j))
        eligible=[(loc,j,w) for loc,j,w,g,*_ in items if not g and w in inside]
        if eligible:
            loc,j,w=rng.choice(eligible)
            other=rng.choice(inside[w])
            cards.append((page,w,(loc,j),other))
    assert len(cards)==26
    originals=[("First",c) for c in cards]+[("Repeat",c) for c in rng.sample(cards,6)]
    originals+=[("Drawn",("Drawn",str(i),("A",0),("B",i))) for i in range(6)]
    rng.shuffle(originals)
    deck=[]
    for kind,(page,w,a,b) in originals:
        if rng.randrange(2):
            a,b=b,a
        deck.append((kind,page,w,a,b))
    return deck


def pictures():
    deck=sample()
    coord=source.ink.b.boxes({p for _,p,*_ in deck if p!="Drawn"})
    views=[]
    for kind,p,w,a,b in deck:
        if p=="Drawn":
            def dims(v):
                return 140 if v[0]=="A" or v[1]<2 else 130
            views.append(["",0,103,[dims(a),0],[dims(b),0]])
            continue
        path=gb.files[p]
        item=gb.manifest[int(path.name[:3])-1]
        assert item["label"]["none"]==[p[1:]] and path.name[4:]==p+".jpg"
        pair=[coord[p][k] for k in (a,b)]
        assert all(x[0]==w for x in pair)
        half=(max(x[2]-x[1] for x in pair)+1)//2+33
        views.append([path.as_uri(),item["width"],half,*[[round((x[1]+x[2])/2),round(x[3])] for x in pair]])
    return views


def main():
    grades="tlttllrrtlxxrtltrlrrrlrrtrxtrllrlllllx"
    deck=sample()
    pictures0=pictures()
    assert len(deck)==len(grades)==38
    keys={p for _,p,*_ in deck if p!="Drawn"}
    coord=source.ink.b.boxes(keys)
    ends={p:{loc:max(i for l,i in d if l==loc) for loc,x,y in source.ink.rows(p,d)[0]}
          for p,d in coord.items()}
    rows=[]
    seen=defaultdict(list)
    for i,((kind,p,w,a,b),view,g) in enumerate(zip(deck,pictures0,grades),1):
        if kind=="Drawn":
            diff=view[3][0]-view[4][0]
            assert g==("l" if diff>0 else "r" if diff<0 else "t")
            rows.append([i,kind,p,"-","-","-","-",g,diff,"-"])
            continue
        kind="Again" if seen[p] else "First"
        width=lambda k:coord[p][k][2]-coord[p][k][1]
        assert sum(int(ends[p][l]==j) for l,j in (a,b))==1
        last="l" if ends[p][a[0]]==a[1] else "r"
        result={"t":"Tie","x":"Unclear"}.get(g,"Wider" if g==last else "Narrower")
        seen[p].append(result)
        rows.append([i,kind,p,w,f"{a[0]} word {a[1]}",f"{b[0]} word {b[1]}",last,g,width(a)-width(b),result])
    print([v for v in seen.values() if len(v)>1])
    for omit in [[],[7,8]]:
        items=[r for r in rows if r[1]=="First" and r[0] not in omit]
        counts=Counter(r[-1] for r in items)
        a,b=counts["Narrower"],counts["Wider"]
        print(counts,sum(comb(a+b,k) for k in range(a,a+b+1)),2**(a+b))
        print(Counter((r[-1],"Narrower" if v<=-5 else "Wider" if v>=5 else "Tie")
                      for r in items for v in [r[-2]*(1 if r[6]=="l" else -1)]))
    with (grid.ROOT/"meaning/room-views.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("card kind page word left right last grade boxes final".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
