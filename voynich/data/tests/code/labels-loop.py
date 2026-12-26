"""Compare the middle shape of the word before dar with agreed readings.

    python tools/labels-loop.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import json
from math import comb
import random
import re

patches=importlib.import_module("labels-patches")
boxes=importlib.import_module("stack-boxes")
page="f84v"
path=grid.ROOT/"sources/yale/pages/154-f84v.jpg"


def locations():
    assert page in patches.readers.t.WORKING_PAGES
    owners={r["page"] for r in grid.read_tsv(grid.ROOT/"pages/text-pages.tsv") if page in r["images"].split(";")}
    assert owners=={page}
    item=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"][153]
    assert item["width"]==2838 and item["label"]["none"]==["84v"]
    coord=boxes.boxes({page})[page]
    data={n:{(k,j):"".join(w) for e in pages[page] for k,j,w in e} for n,pages in patches.sample()}
    samples=[(14,9,"dal",1980,1245)]
    assert [d[14,9] for d in data.values()]==["dal","dol","dol"]
    for (k,j),w in data["ZL"].items():
        if not re.fullmatch(r".[ao][lr]",w) or not all(d.get((k,j))==w for d in data.values()):
            continue
        box=coord.get((f"{page}.{k}",j))
        if box and w==box[0]:
            samples.append((k,j,w,round((box[1]+box[2])/2),round(box[3])))
    assert len(samples)==16
    random.Random(351).shuffle(samples)
    return samples


def deck():
    offsets=[(2,9),(29,1),(-13,23),(6,-35),(-9,3),(23,14),(1,1),(0,8),
             (5,2),(-2,0),(11,10),(15,1),(-11,1),(36,4),(-3,9),(2,8)]
    cards=[(k,j,w,x+a,y+b) for (k,j,w,x,y),(a,b) in zip(locations(),offsets)]
    rng=random.Random(1351)
    cards+=rng.sample(cards,5)
    rng.shuffle(cards)
    return cards


def main():
    cards=deck()
    readings="oaooxxoaoaaooooaoxaxa"
    assert len(cards)==len(readings)==21
    views=defaultdict(list)
    for i,(card,g) in enumerate(zip(cards,readings),1):
        views[card].append((i,g))
    rows=[]
    for (k,j,w,x,y),v in views.items():
        kind="Question" if (k,j)==(14,9) else "Compare"
        rows.append([k,j,w,kind,x,y," / ".join(str(i) for i,g in v)," / ".join(g for i,g in v)])
    print(*rows,sep="\n")
    plain=[(r[2],r[7][0]) for r in rows if r[3]=="Compare"]
    print(Counter((w[1],g) for w,g in plain))
    for suffixes in [("",),("l","r")]:
        hist=Counter({0:1})
        target=0
        for end in suffixes:
            cases=[(w[1],g) for w,g in plain if w.endswith(end) and g!="x"]
            n=len(cases)
            a=sum(t=="a" for t,g in cases)
            b=sum(g=="a" for t,g in cases)
            target+=sum(t==g=="a" for t,g in cases)
            new=Counter()
            for k in range(max(0,a+b-n),min(a,b)+1):
                for j,c in hist.items():
                    new[j+k]+=c*comb(a,k)*comb(n-a,b-k)
            hist=new
        print(suffixes,target,sum(c for k,c in hist.items() if k>=target),sum(hist.values()))
    with (grid.ROOT/"meaning/labels-loop.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("line number word kind x y views marks".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
