"""Compare gaps seen on the page with a search for enclosed paper.

python tools/labels-open.py sources/corpora [--view SCRATCH_DIRECTORY]
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import json
import numpy as np
from pathlib import Path
from PIL import Image
import random
import sys


def examples():
    import texts_all as t
    dev={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}&t.DEV
    listed=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    single={p for p in dev if [r["page"] for r in listed if p in r["images"].split(";")]==[p]
            and any(r["page"]==p and r["images"]==p for r in listed)}
    items=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
    pages=defaultdict(list)
    data={}
    for i,r in enumerate(grid.read_tsv(grid.ROOT/"meaning/labels-centers.tsv")):
        p=r["line"].partition(".")[0]
        assert p in single
        pages[p].append((i,r))
    for p,rows in pages.items():
        path,=list((grid.ROOT/"sources/yale/pages").glob("*-"+p+".jpg"))
        assert path.name[4:]==p+".jpg" and items[int(path.name[:3])-1]["label"]["none"]==[p[1:]]
        with Image.open(path) as photo:
            for i,r in rows:
                a,b,x,y=[int(r[k]) for k in ("autoX","autoY","x","y")]
                assert min(x,a)>=60 and min(y,b)>=40 and max(x,a)+61<=photo.width and max(y,b)+41<=photo.height
                patch=np.asarray(photo.crop((a-60,b-40,a+61,b+41)).convert("L"))
                view=photo.crop((x-28,y-26,x+29,y+27))
                data[i]=(r["line"],r["n"],r["word"],x-a,y-b,patch,view)
    assert set(data)==set(range(46))
    v,u=np.mgrid[-40:41,-60:61]
    for i in range(12):
        rad=10+i%4
        mask=((u*u+v*v)<=rad**2)&((u*u+v*v)>=(rad-3)**2)
        gap=(0,3,7)[i//4]
        if gap:
            axis,side=[(u,v),(u,-v),(v,u),(v,-u)][i%4]
            mask&=~((abs(axis)<=gap//2)&(side>0))
        im=np.where(mask,35,240).astype("uint8")
        data[46+i]=("Circle",str(i+1),str(gap),0,0,im,Image.fromarray(im[14:67,32:89]))
    return data


def deck():
    rng=random.Random(431)
    keys=list(range(58))+rng.sample(range(46),10)
    rng.shuffle(keys)
    return keys


def display(data,root):
    assert grid.ROOT.resolve() not in root.resolve().parents and root.resolve()!=grid.ROOT.resolve()
    for sheet in range(2):
        html=["<style>body{margin:0;display:grid;grid-template-columns:repeat(6,194px);font:16px Arial}div{text-align:center;height:188px}img{width:171px;height:159px;display:block;margin:0 auto}</style>"]
        for j,i in enumerate(deck()[sheet*36:sheet*36+36],1+sheet*36):
            data[i][-1].save(root/f"loop-{j}.png")
            html.append(f'<div>{j}<img src="loop-{j}.png"></div>')
        (root/f"loops-{sheet}.html").write_text("".join(html),encoding="utf8")

marks="occoox occcxo ccocoo cccoco xcoxoo cxccoo coocco oxooox ccocxo ccoocc cccooo co".replace(" ","")


def main():
    data=examples()
    if "--view" in sys.argv:
        display(data,Path(sys.argv[sys.argv.index("--view")+1]))
        return
    holes=importlib.import_module("labels-holes")
    assert len(marks)==len(deck())
    first={}
    counts=Counter()
    repeated=Counter()
    initials=Counter()
    with (grid.ROOT/"meaning/labels-open.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("card line position word call earlier search dx dy".split())
        for j,(i,call) in enumerate(zip(deck(),marks),1):
            line,n,w,x,y,patch,view=data[i]
            found=holes.holes(patch)
            if found:
                _,a,b=found[0]
                dx,dy=a-x,b-y
                status="Close" if max(abs(dx),abs(dy))<=5 else "Off"
            else:
                dx=dy="-"
                status="Miss"
            label={"c":"Closed","x":"Unclear","o":"Open"}[call]
            if i in first:
                old,previous=first[i]
                repeated[previous,label]+=1
            else:
                old="-"
                first[i]=j,label
                if i<46:
                    counts[status,label]+=1
                    initials[w[0],status,label]+=1
                else:
                    counts["Gap "+w,label,status]+=1
            wr.writerow([j,line,n,w,label,old,status,dx,dy])
    assert len(first)==58
    print(counts)
    print(repeated)
    print(initials)


if __name__=="__main__":
    main()
