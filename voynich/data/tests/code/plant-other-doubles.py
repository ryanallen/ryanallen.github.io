"""Test common doubles on clear lines in other parts of the working text."""
from collections import Counter,defaultdict
import csv
import importlib
import itertools

import grid

place = importlib.import_module("plant-placement")
around = importlib.import_module("plant-around")


def rows():
    t,w,starts = around.warm.long.layout()
    fit = {p[0] for p in around.warm.subset(t,"Plants",w,starts)[0]["pages"][2:]}
    assert len(fit)==78
    gaps = around.check.marks(t,w)
    by = defaultdict(lambda:defaultdict(list))
    for (p,_,_,hand,kind),ls in zip(t["pages"],t["lines"],strict=True):
        if kind=="herbal":
            group = "Fit" if p in fit else "Other" if hand!="1" else "Rest"
        else:
            group = {"biological":"Baths","stars":"Stars","pharmaceutical":"Jars"}.get(kind)
        if not group:
            continue
        for n,_,_,_,line in ls:
            if (p,line) in gaps:
                continue
            for ok,g in itertools.groupby(range(n),lambda i:(p,line,i) in w):
                if ok:
                    a = [w[p,line,i] for i in g]
                    if len(a)>=3:
                        by[group][p].append(a)
    for group in ("Fit","Baths","Stars","Jars","Other","Rest"):
        pages = by[group]
        lines = [a for page in pages.values() for a in page]
        c = Counter(u for a in lines for u in a)
        if not c:
            print("No eligible words",group)
            continue
        first = min(c,key=lambda u:(-c[u],u))
        for pick,word in (("Top",first),("Fixed","daiin"),("Fixed","chol")):
            for name,blocks in (("Line",[[a] for a in lines]),("Page",list(pages.values()))):
                obs,exp,low,high,both,_ = place.count(blocks,word)
                yield [group,len(pages),len(lines),sum(c.values()),pick,word,c[word],name,
                       obs,exp,low,high,both]


if __name__=="__main__":
    data = list(rows())
    assert data[0][3]==3592 and data[0][8:10]==[4,8.038961]
    with (grid.ROOT/"meaning/plant-other-doubles.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section pages lines words pick word count mix observed expected low high both".split())
        wr.writerows(data)
    for r in data:
        if r[4]=="Top" or r[7]=="Page":
            print(*r)
