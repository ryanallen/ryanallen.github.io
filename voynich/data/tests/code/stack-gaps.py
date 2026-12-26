"""Grade visible gaps in three loops on words from the same page.

    python tools/stack-gaps.py sources/corpora
"""
import csv
from collections import defaultdict
import grid
import importlib
from math import comb
import random

fixed=importlib.import_module("stack-light-boxes")


def deck():
    used={(r["line"],int(r["j"])) for r in grid.read_tsv(grid.ROOT/"meaning/stack-aim.tsv")}
    rng=random.Random(441)
    pages=defaultdict(list)
    for (p,w),g in sorted(fixed.cases().items()):
        choices=[t for t in g if (t[1],t[2]) not in used and sum(r[1]==t[1] for r in g)==1]
        pairs=[(a,b) for a in choices for b in choices if a[4]==w and b[4]!=w and a[1]!=b[1]]
        pages[p].extend(pairs)
    data=[]
    pos=fixed.boxes.boxes(pages)
    for p,pairs in sorted(pages.items()):
        if pairs:
            for q,l,j,w,u,x,y in rng.choice(pairs):
                data.append((q,l,j,w,u,pos[q][l,j][2]-43,y))
    data+=rng.sample(data,10)
    rng.shuffle(data)
    return data


def main():
    data=deck()
    marks="oco cxx ccc cxc xxx xcc occ cco cox ccc cco cxo cco coo oxx ccc oxx cco xco xxx ccc ccx ccc xcx xcx cxo cxo cxc coo ccc cxx cxc cxo oco xcx xxx cco ccc cxc ccc cco oxc ccc cxo xxo ccc oxo cxo oxc cxc cxo xcc ccx ccx ccc cxc cxc ccc cxc xxc cxo oox cxc ccc ccc ccx oco ccc ccc ccc".split()
    assert len(data)==len(marks)==70
    groups=defaultdict(dict)
    repeated=[]
    rows=[]
    names={"x":"Unclear","o":"Open","c":"Closed"}
    for i,((p,l,j,w,u,x,y),m) in enumerate(zip(data,marks),1):
        kind=u!=w
        rep=kind in groups[p]
        if rep:
            repeated.append((groups[p][kind],m))
        groups[p].setdefault(kind,m)
        rows.append([i,l,j,u,x,y,*[names[c] for c in m],"Yes" if rep else "No"])
    for i,what in enumerate(("Foot","Top","Last")):
        pairs=[(g[True][i],g[False][i]) for g in groups.values()]
        usable=[(a,b) for a,b in pairs if "x" not in (a,b)]
        pos=usable.count(("o","c"))
        neg=usable.count(("c","o"))
        n=pos+neg
        low=sum((a=="o")-(b!="c") for a,b in pairs)
        high=sum((a!="c")-(b=="o") for a,b in pairs)
        print(what,len(pairs),len(usable),pos,neg,usable.count(("o","o")),low,high)
        print("Chance",sum(comb(n,j) for j in range(pos,n+1)),2**n)
        print("Repeats",sum(a[i]==b[i] for a,b in repeated),[(a[i],b[i]) for a,b in repeated])
    with (grid.ROOT/"meaning/stack-gaps.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("id line j reading x y bottom top last repeat".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
