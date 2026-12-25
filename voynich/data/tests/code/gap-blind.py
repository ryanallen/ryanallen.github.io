"""Compare the same neighboring shapes in words and across spaces.

    python tools/gap-blind.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import json
import random
from math import comb

wc=importlib.import_module("whole-counts")
examples=importlib.import_module("first-gaps")
pages=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
files={p.name.split("-",1)[1][:-4]:p for p in (grid.ROOT/"sources/yale/pages").glob("*-*.jpg")}
manifest=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
allowed={k for k in wc.ink.keys if k in files and
         [p["page"] for p in pages if k in p["images"].split(";")]==[k] and
         any(p["page"]==k and p["images"]==k for p in pages) and
         manifest[int(files[k].name.split("-")[0])-1]["label"]["none"]==[k[1:]]}


def sample():
    copies=[wc.sample(grid.read_voynich())[0],*[wc.sample(wc.readers.read(f,allowed))[0]
                               for f in ("IT2a-n.txt","RF1b-e.txt")]]
    groups=defaultdict(lambda:[[],[]])
    for loc,row in copies[0].items():
        p=row["page"]
        hand=row["hand"]
        if p not in allowed or wc.ink.keys[p]!="B" or hand not in ("2","3") or loc in examples.views:
            continue
        if not all(loc in c for c in copies):
            continue
        lines=[c[loc]["body"].split(".") for c in copies]
        box=wc.ink.coords[p].get((loc,1))
        if not box:
            continue
        w,x,z,y=box
        if not w.isalpha() or not all(t[0]==w for t in lines):
            continue
        letters=wc.ink.q.maker.edge.signs({"body":w})
        for pair in ("so","lk"):
            between=w.endswith(pair[0]) and all(len(t)>1 and t[1].startswith(pair[1]) for t in lines)
            if not between and pair not in w:
                continue
            j=len(letters) if between else len(wc.ink.q.maker.edge.signs({"body":w[:w.index(pair)+1]}))
            center=round(x+(z-x)*j/len(letters))
            groups[hand,pair][int(between)].append((p,loc,w,j,center,round(y)))
    pairs=[]
    for (hand,kind),(inside,space) in sorted(groups.items()):
        for a in sorted(space,key=lambda t:(t[3],t[1])):
            if not inside:
                break
            b=min(inside,key=lambda t:(abs(t[3]-a[3]),t[0]!=a[0],t[1]))
            inside.remove(b)
            pairs.append((hand,kind,a,b))
    rng=random.Random(275)
    deck=[(kind,v) for _,kind,a,b in pairs for v in (a,b)]
    deck+=rng.sample(deck,min(6,len(deck)))
    rng.shuffle(deck)
    return pairs,deck


estimates=[17,0,37,22,37,15,10,26,31,23,22,22,9,0,29,10,33,9,0,6,7,22,9,32,22,37,0,34,7,9,6,15,14,24,22,9]


def main():
    pairs,deck=sample()
    assert len(deck)==len(estimates)
    seen=defaultdict(list)
    for j,((pair,item),grade) in enumerate(zip(deck,estimates),1):
        seen[item].append((j,grade))
    rows=[]
    print("Repeat readings",[v for v in seen.values() if len(v)>1])
    for hand,kind,a,b in pairs:
        x,y=seen[a][0][1],seen[b][0][1]
        rows.append([hand,kind,a[1],a[2],a[3],x,b[1],b[2],b[3],y,x-y])
    print(*rows,sep="\n")
    n=sum(r[-1]!=0 for r in rows)
    k=sum(r[-1]>0 for r in rows)
    print(k,n,sum(comb(n,i) for i in range(k,n+1)),2**n)
    with (grid.ROOT/"meaning/gap-blind.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("hand pair line word place gap other joined pos inner diff".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
