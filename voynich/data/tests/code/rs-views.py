"""Compare final strokes on three lines with other words on the same scans.

    python tools/rs-views.py sources/corpora

Coordinates are the approximate right ends of words in the Yale scans.
The disputed words were located by inspecting the surrounding writing.
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import json
import random

b=importlib.import_module("stack-boxes")
places=importlib.import_module("rs-places")
manifest=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
targets={"f20v":("f20v.5",5,1652,1004),"f104v":("f104v.22",8,2119,1604),"f90r1":("f90r1.6",7,4830,1135)}
sources={"f20v":"040-f20v.jpg","f104v":"186-f104v.jpg","f90r1":"164-f89v+f90r-part.jpg"}
files={p:grid.ROOT/"sources/yale/pages"/s for p,s in sources.items()}
grades="duuuduudddudxduddduuddddxduudduu"


def sample():
    keys={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    assert set(targets)|{"f89v1","f89v2","f90r2"}<=keys
    pages=grid.read_tsv(grid.ROOT/"pages/text-pages.tsv")
    for p,src in sources.items():
        labels=manifest[int(src[:3])-1]["label"]["none"]
        assert labels==(["89v (part) and 90r"] if p=="f90r1" else [p[1:]])
        use={r["page"] for r in pages if src[4:-4] in r["images"].split(";")}
        assert p in use and use<=keys
    coord=b.boxes(targets)
    rng=random.Random(341)
    known=defaultdict(list)
    for page,k,i,hand,a,v,c in places.locations():
        if page not in targets or not a==v==c:
            continue
        box=coord[page].get((k,i))
        if box and box[0]==a:
            known[page,a[-1]].append((page,k,a,i,box[2],round(box[3]),"Compare"))
    chosen=[]
    for p,(k,i,x,y) in targets.items():
        r,=[r for r in grid.read_voynich() if r["locus"]==k and not r["sequence"]]
        w=grid.words_of(r["body"],False)[i-1]
        assert w in ("shor","sheor","qokeos")
        chosen.append((p,k,w,i,x,y,"Question"))
        for letter in "rs":
            possible=known[p,letter]
            chosen.extend(rng.sample(possible,min(len(possible),6)))
    deck=chosen+[x for x in chosen if x[-1]=="Question"]+rng.sample([x for x in chosen if x[-1]=="Compare"],4)
    rng.shuffle(deck)
    return chosen,[("",x) for x in deck]


def main():
    chosen,deck=sample()
    assert len(grades)==len(deck)
    views=defaultdict(list)
    for j,((_,item),g) in enumerate(zip(deck,grades),1):
        views[item].append((j,{"d":"Down","u":"Up","x":"Unclear"}[g]))
    rows=[]
    for item in chosen:
        p,k,w,i,x,y,kind=item
        numbers=" / ".join(str(j) for j,g in views[item])
        rating=" / ".join(g for j,g in views[item])
        rows.append([p,k,i,w,kind,x,y,numbers,rating])
        if kind=="Question":
            print(*rows[-1])
    print(Counter((x[2][-1],views[x][0][1]) for x in chosen if x[-1]=="Compare"))
    print("Repeated",[(x[0],v) for x,v in views.items() if len(v)>1])
    with (grid.ROOT/"meaning/rs-views.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line place word kind x y cards stroke".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
