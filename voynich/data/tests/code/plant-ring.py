"""Check the two reported readings against the other ar and or endings on 36v."""
import csv
import importlib

import grid

height = importlib.import_module("round-height")
readings = importlib.import_module("plant-readings")


def rows():
    p = "f36v"
    assert p in height.eligible()
    sites = {(k,i):v for (k,i),v in height.triples.boxes.boxes({p})[p].items()
             if v[0].endswith(("ar","or"))}
    data = [d for _,_,d in readings.copies({k for k,i in sites})]
    agreed = {k:v for k,v in sites.items() if all(d.get(k[0],[])[k[1]-1:k[1]]==[v[0]] for d in data)}
    assert len(agreed)==8
    order = [(6,2),(2,5),(5,4),(7,3),(2,1),(4,1),(2,6),(2,7),(5,1),(2,1),(2,5),(2,6)]
    assert {(f"{p}.{l}",i) for l,i in order}==set(agreed)|{("f36v.2",1)}
    grades = "ooaoaoaooaoa"
    for n,((l,i),grade) in enumerate(zip(order,grades,strict=True),1):
        line = f"{p}.{l}"
        if (line,i) in agreed:
            _,_,x,y = agreed[line,i]
        else:
            x,y = 1069,678
        zl,it,rf = [d[line][i-1] for d in data[::2]]
        yield [n,line,i,int(x)-113,int(y+0.5)-49,zl,it,rf,grade,int(n>9)]


if __name__=="__main__":
    data = list(rows())
    assert [r[8] for r in data[9:]]==[data[j-1][8] for j in (5,2,7)]
    with (grid.ROOT/"meaning/plant-ring.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("card line word x y zl it rf reading repeat".split())
        wr.writerows(data)
    for r in data:
        print(*r)
