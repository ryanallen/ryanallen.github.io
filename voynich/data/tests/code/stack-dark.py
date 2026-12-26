"""Measure the center of the upper loop against nearby ink and paper.

python tools/stack-dark.py sources/corpora [--view SCRATCH_DIRECTORY]
"""
from collections import Counter,defaultdict
import csv
import grid
import json
import numpy as np
from pathlib import Path
from PIL import Image
import random
import sys


def sample():
    import texts_all as t
    dev={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}&t.DEV
    pl=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    single={p for p in dev if [r["page"] for r in pl if p in r["images"].split(";")]==[p] and any(r["page"]==p and r["images"]==p for r in pl)}
    import importlib
    boxes=importlib.import_module("stack-boxes")
    rows=[r for r in grid.read_tsv(grid.ROOT/"meaning/stack-gaps.tsv") if r["repeat"]=="No"]
    pages={r["line"].partition(".")[0] for r in rows}
    assert pages<=single
    coord=boxes.boxes(pages)
    pairs=[]
    for r in rows:
        line=r["line"]
        page=line.partition(".")[0]
        j=int(r["j"])
        choices=[(abs(k-j),k,b) for (l,k),b in coord[page].items() if l==line and k!=j and b[0].endswith("dy") and b[0].count("d")==1 and b[0].isalpha()]
        if choices:
            _,k,b=min(choices)
            pairs.append(((page,line,j,int(r["x"]),int(r["y"])),(page,line,k,b[2]-43,round(b[3]))))
    rng=random.Random(442)
    out=[]
    for p in sorted(pages):
        out.extend(rng.choice([pair for pair in pairs if pair[0][0]==p]))
    assert len(out)==60
    return out


def deck():
    rng=random.Random(1442)
    nums=list(range(78))+rng.sample(range(60),10)
    rng.shuffle(nums)
    return nums


def pictures():
    items=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
    groups=defaultdict(list)
    result={}
    for i,(p,line,j,x,y) in enumerate(sample()):
        groups[p].append((i,line,j,x,y))
    for p,points in groups.items():
        path,=list((grid.ROOT/"sources/yale/pages").glob("*-"+p+".jpg"))
        assert path.name[4:]==p+".jpg" and items[int(path.name[:3])-1]["label"]["none"]==[p[1:]]
        with Image.open(path) as im:
            for i,line,j,x,y in points:
                assert x>=80 and y>=80 and x+81<=im.width and y+81<=im.height
                result[i]=(line,j,x,y,im.crop((x-80,y-80,x+81,y+81)))
    rng=np.random.default_rng(442)
    v,u=np.mgrid[-80:81,-80:81]
    for i in range(18):
        shade=[22,60,125][i//6]
        mode=["Solid","Ring","Broken"][i%3]
        r=7 if (i//3)%2==0 else 10
        a,b=rng.integers(-10,11),rng.integers(-24,-10)
        d=(u-a)**2+(v-b)**2
        ink=(d<=r*r)
        if mode!="Solid":
            ink&=d>=(r-4)**2
        if mode=="Broken":
            ink&=~((v<b)&(abs(u-a)<=2))
        d=(u-a+4)**2+(v-b-r-10)**2
        ink|=(d<13**2)&(d>=8**2)
        mat=215+rng.normal(0,5,d.shape)-ink*shade
        result[60+i]=(mode,shade,50+a,50+b,Image.fromarray(mat.clip(0,255).astype("uint8")))
    return result


def display(data,root):
    assert grid.ROOT.resolve() not in root.resolve().parents and root.resolve()!=grid.ROOT.resolve()
    for block in range(4):
        html=["<style>body{margin:0;display:grid;grid-template-columns:repeat(5,266px);font:12px Arial}div{height:255px;position:relative}b{color:blue;font-size:16px}span,img{position:absolute}img{left:23px;top:21px;width:222px;height:222px}</style>"]
        for n,i in enumerate(deck()[block*25:block*25+25],block*25+1):
            data[i][-1].crop((30,30,131,131)).save(root/f"upper-{n}.png")
            html.append(f'<div><b>{n}</b><img src="upper-{n}.png">')
            for k in range(10,100,10):
                html.append(f'<span style="left:{17+2.2*k}px;top:4px">{k}</span><span style="top:{15+2.2*k}px;left:3px">{k}</span>')
            html.append("</div>")
        (root/f"upper-{block}.html").write_text("".join(html),encoding="utf8")

calls="l64,39 x g27,28 l49,37 l49,37 l45,27 l53,37 l49,32 l46,37 d56,28 l52,24 g59,38 d61,39 l30,37 l43,36 l59,41 x g57,39 l59,46 l49,36 l42,37 l57,37 g55,33 l59,50 l53,40 d56,35 g56,39 x g62,33 g54,35 l51,38 l46,46 d52,44 l58,43 l53,40 l56,42 l30,37 l50,36 x l62,34 l55,29 l46,46 g64,43 d43,35 d58,30 d65,38 l47,43 g43,34 l54,37 l43,35 l58,30 l50,35 l54,35 l59,40 d33,44 g41,39 l45,42 l55,31 l52,43 l51,41 g60,26 l54,35 l60,60 l48,36 g56,39 l58,45 l40,44 l48,35 l51,33 l57,38 d28,43 l47,26 x l49,38 g42,37 d46,30 d51,33 g65,35 l59,41 l54,43 l69,36 g63,43 d53,29 l57,39 l37,43 l46,42 l50,41 l52,42".split()


def center(im,x,y):
    square=im[y-15:y+16,x-15:x+16]
    assert square.shape==(31,31)
    low,high=np.percentile(square,[5,90])
    assert high>low
    avg=im[y-1:y+2,x-1:x+2].mean()
    return (high-avg)/(high-low),high-low


def rows(data):
    assert len(calls)==len(deck())==88
    first={}
    for j,(i,c) in enumerate(zip(deck(),calls),1):
        l,n,u,v,im=data[i]
        label={"l":"Light","d":"Dark","g":"Gap","x":"Unclear"}[c[0]]
        paired=i//2+1 if i<60 else "-"
        note=first.get(i,"-")
        first.setdefault(i,j)
        if label=="Unclear":
            yield [j,paired,l,n,label,note,"-","-","-","-","-","-"]
            continue
        a,b=map(int,c[1:].split(","))
        x,y=30+a,30+b
        arr=np.asarray(im.convert("L"))
        estimates=[center(arr,x+h,y+k) for h,k in [(0,0),(2,0),(-2,0),(0,2),(0,-2)]]
        score,contrast=estimates[0]
        dark=sum(s>=.5 for s,_ in estimates)
        orig="-"
        if i>=60:
            orig=max(abs(u-a),abs(v-b))
        yield [j,paired,l,n,label,note,a,b,round(contrast,2),round(score,4),dark,orig]


if __name__=="__main__":
    data=pictures()
    if "--view" in sys.argv:
        display(data,Path(sys.argv[sys.argv.index("--view")+1]))
        sys.exit()
    table=list(rows(data))
    repeats=Counter()
    pairs=defaultdict(list)
    drawn=Counter()
    labels=Counter()
    for row in table:
        j,i,l,n,c,prev,*_=row
        if prev!="-":
            repeats[table[prev-1][4],c]+=1
        elif i=="-":
            drawn[l,c,row[9]>=.5]+=1
        else:
            pairs[i].append(row)
            labels[c,"-" if c=="Unclear" else row[9]>=.5]+=1
    assert len(pairs)==30 and all(len(v)==2 for v in pairs.values())
    print("Repeat",repeats,"Drawn",drawn,"Photo",labels)
    usable=[(a,b) for a,b in pairs.values() if "-" not in [a[9],b[9]]]
    print(len(usable),Counter(sum(row[9]>=.5 for row in pair) for pair in usable))
    for a,b in usable:
        if max(a[9],b[9])>=.5:
            print([(r[0],r[2],r[4],*r[8:11]) for r in [a,b]])
    with (grid.ROOT/"meaning/stack-dark.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("picture pair line word grade repeat x y contrast darkness dark error".split())
        w.writerows(table)
