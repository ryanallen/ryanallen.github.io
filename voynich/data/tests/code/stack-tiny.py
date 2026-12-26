"""Can a tiny hole look solid? Judge the same centers with the rest hidden.

python tools/stack-tiny.py sources/corpora [--view SCRATCH_DIRECTORY]
"""
import csv
from collections import Counter
import grid
import importlib
import numpy as np
from pathlib import Path
from PIL import Image
import random
from scipy.ndimage import gaussian_filter
import sys

study=importlib.import_module("stack-dark")


def cases():
    cards=study.pictures()
    data=[]
    for i,c in dict(zip(reversed(study.deck()),reversed(study.calls))).items():
        if i>=60 or c=="x":
            continue
        a,b=map(int,c[1:].split(","))
        line,j,x,y,im=cards[i]
        x,y=a+30,b+30
        data.append((study.deck().index(i)+1,line,c[0],"-",im.crop((x-20,y-20,x+21,y+21))))
    assert len(data)==55
    rng=np.random.default_rng(527)
    v,u=np.mgrid[-20:21,-20:21]
    d=u*u+v*v
    for shade in [25,125]:
        for gap in [0,1,3,5,7]:
            for r in [7,8,9,10]:
                ink=(d<=r*r)&(d>=(gap/2)**2)
                surface=213-shade*gaussian_filter(ink.astype(float),1)+rng.normal(0,4,d.shape)
                data.append(("-",str(shade),"-",gap,Image.fromarray(surface.clip(0,255).astype("uint8"))))
    random.Random(527).shuffle(data)
    return data


def display(cards,root):
    assert grid.ROOT.resolve() not in root.resolve().parents and root.resolve()!=grid.ROOT.resolve()
    for b in range(2):
        html=["<style>body{margin:0;display:grid;grid-template-columns:repeat(8,154px);font:14px Arial}div{text-align:center;height:154px}img{display:block;margin:auto;width:125px;height:125px}</style>"]
        for j,row in enumerate(cards[b*48:b*48+48],1+b*48):
            row[-1].crop((8,8,33,33)).save(root/f"tiny-{j}.png")
            html.append(f'<div>{j}<img src="tiny-{j}.png"></div>')
        (root/f"tiny-{b}.html").write_text("".join(html),encoding="utf8")

marks="lxlllldl lldllldl lldldlld llllldll llldllld ldlxllld ldllllll ldllllll ldlllldl dllllllx ldddllld lllllld".replace(" ","")


def rows(cards):
    assert len(cards)==len(marks)==95
    names={"l":"Light","d":"Dark","x":"Unclear","g":"Gap","-":"-"}
    for i,((num,line,old,hole,im),mark) in enumerate(zip(cards,marks),1):
        arr=np.asarray(im.convert("L"))
        vals=[study.center(arr,20+a,20+b)[0] for a,b in [(0,0),(2,0),(-2,0),(0,2),(0,-2)]]
        yield [i,num,line,hole,names[old],names[mark],round(vals[0],4),sum(s>=.5 for s in vals)]


if __name__=="__main__":
    cards=cases()
    if "--view" in sys.argv:
        display(cards,Path(sys.argv[sys.argv.index("--view")+1]))
        sys.exit()
    data=list(rows(cards))
    assert len({r[1] for r in data if r[1]!="-"})==55
    print(Counter((r[4],r[5],r[7]==5) for r in data if r[1]!="-"))
    print(Counter((r[3],r[5],r[7]==5) for r in data if r[1]=="-"))
    print([r[:6] for r in data if r[5]=="Unclear"])
    with (grid.ROOT/"meaning/stack-tiny.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("card old line hole first next value count".split())
        wr.writerows(data)
