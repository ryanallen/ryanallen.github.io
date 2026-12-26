"""Compare the scanned spaces after sy with other spaces on those same lines."""
import csv
import importlib
from pathlib import Path
import random
import sys

import grid

around = importlib.import_module("plant-around")
st = importlib.import_module("stem-words")


def photo(p):
    assert p in st.dev
    if p!="f90v1":
        return st.photo(p)[0]
    assert [r["page"] for r in st.pl if "f90v-part" in r["images"].split(";")]==[p]
    assert st.manifest[165]["label"]["none"]==["90v (part)"]
    return grid.ROOT/"sources/yale/pages/166-f90v-part.jpg"


def spaces():
    t,w,_ = around.tiny.context()
    gaps = around.check.marks(t,w)
    keys = [(p[0],l,i,n) for p,ls in zip(t["pages"],t["lines"],strict=True)
            for n,_,_,_,l in ls for i in range(1,n-1) if w.get((p[0],l,i))=="sy"]
    pages = {p for p,l,i,n in keys}
    assert pages<=st.dev and len(keys)==10
    boxes = st.lost.raw(pages)
    rng = random.Random(593)
    data = []
    for p,l,i,n in keys:
        breaks = gaps[p,l]
        assert i+1 in breaks
        options = [j for j in range(1,n) if j not in breaks and (l,j) in boxes and (l,j+1) in boxes]
        other = rng.choice([j for j in options if j-1 not in breaks and j>1] or options)
        for label,j in [("Marked",i+1),("Other",other)]:
            a,b = boxes[l,j],boxes[l,j+1]
            if label=="Marked":
                assert a[0]=="sy"
            x1,x2 = int(a[4]),int(b[2])
            y = sum(int(box[z]) for z in (3,5) for box in (a,b))//4
            data.append([p,l,j,label,x1,x2,y])
    rng.shuffle(data)
    return data


def view(folder):
    assert grid.ROOT.resolve() not in folder.resolve().parents and folder.resolve()!=grid.ROOT.resolve()
    html = ['<style>body{margin:0;display:grid;grid-template-columns:repeat(4,350px);font:14px Arial}div{height:169px;text-align:center}section{height:148px;width:346px;background-repeat:no-repeat}</style>']
    for i,(p,l,j,label,x1,x2,y) in enumerate(spaces(),1):
        x = (x1+x2)//2
        html.append(f'<div>{i}<section style="background-image:url({photo(p).as_uri()});background-position:{173-x}px {74-y}px"></section></div>')
    (folder/"plant-places.html").write_text("".join(html),encoding="utf8")


if __name__ == "__main__":
    if "--view" in sys.argv:
        view(Path(sys.argv[-1]))
    else:
        visible = {1,5,6,7,8,11,13,17,18,19}
        with (grid.ROOT/"meaning/plant-places.tsv").open("w",encoding="utf8",newline="") as f:
            wr = csv.writer(f,delimiter="\t",lineterminator="\n")
            wr.writerow("view page line place group left right center plant".split())
            for j,row in enumerate(spaces(),1):
                wr.writerow([j,*row,"Yes" if j in visible else "No"])
