"""Widths near narrow picture breaks on plant pages with comparison lines.

python tools/stem-words.py sources/corpora [--view SCRATCH_DIRECTORY]
"""
import collections
import csv
import grid
import numpy as np
from pathlib import Path
from PIL import Image
import random
import sys

import texts_all as t
dev={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}&t.DEV
pl=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
single={p for p in dev if [r["page"] for r in pl if p in r["images"].split(";")]==[p] and any(r["page"]==p and r["images"]==p for r in pl)}
import importlib,json
lost=importlib.import_module("room-lost-words")
pages={r['page'] for r in grid.read_tsv(grid.HOLDOUT) if r['page'] in single and r['section']=='H' and r['hand']=='1' and r['currier']=='A'}
assert 'f53r' in pages
boxes=lost.raw(pages)
manifest=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
def photo(p):
    assert p in pages
    path,=list((grid.ROOT/"sources/yale/pages").glob("*-"+p+".jpg"))
    item=manifest[int(path.name[:3])-1]
    assert path.name[4:]==p+".jpg" and item["label"]["none"]==[p[1:]]
    return path,item["width"]


def locate():
    candidates=collections.defaultdict(list)
    for r in grid.read_voynich():
        p=r["page"]
        if p not in pages or r["unit"]!="P" or r["sequence"]:continue
        l=r["locus"]
        ws=grid.words_of(r["body"],False)
        for j in range(1,len(ws)):
            b,c=boxes.get((l,j)),boxes.get((l,j+1))
            if not b or not c or not all(t[7][:1].isdigit() for t in [b,c]):continue
            gap=int(c[2])-int(b[4])
            if gap<70:continue
            x=(int(c[2])+int(b[4]))//2
            y=(int(b[3])+int(b[5])+int(c[3])+int(c[5]))//4
            candidates[p].append((l,j,x,y,gap,len(ws)))
    hits={}
    for p,rows in candidates.items():
        chosen=[r for r in rows if any(r[0]!=s[0] and abs(s[2]-r[2])<=90 and abs(s[3]-r[3])<=155 for s in rows)]
        if chosen:hits[p]=chosen
    return hits


def cards():
    data=[(p,*r) for p,rows in sorted(locate().items()) for r in rows if r[4]<=165]
    assert len(data)==144
    random.Random(499).shuffle(data)
    return data


def display(root):
    assert grid.ROOT.resolve() not in root.resolve().parents and root.resolve()!=grid.ROOT.resolve()
    sample=cards()
    for p in sorted(set(row[0] for row in sample)):
        with Image.open(photo(p)[0]) as im:
            for j,(q,line,k,x,y,gap,n) in enumerate(sample,1):
                if p==q:
                    im.crop((x-110,y-80,x+110,y+80)).save(root/f"stem-{j}.png")
    for b in range(4):
        html=["<style>body{margin:0;display:grid;grid-template-columns:repeat(6,228px);font:14px Arial}div{text-align:center;height:183px}img{display:block;margin:auto}</style>"]
        for j in range(1+b*36,37+b*36):
            html.append(f'<div>{j}<img src="stem-{j}.png"></div>')
        (root/f"stems-{b}.html").write_text("".join(html),encoding="utf8")

marks="psnsps sppsss pppsss sspssx psssps spssss spssss spspsp ssppss psspss spsspp pspspp pssssp spspsp nsssps sspsss spsssp sspsss ppspps spssss psppss spsppp sssssp psppsp".replace(" ","")


def layout():
    sheets={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["page"] in pages}
    widths={p:photo(p)[1] for p in pages}
    lines={}
    plain=collections.defaultdict(list)
    clean={}
    for r in grid.read_voynich():
        p=r["page"]
        if p not in pages or r["unit"]!="P" or r["sequence"]:
            continue
        l=r["locus"]
        words=grid.words_of(r["body"],False)
        n=len(words)
        line=[boxes.get((l,j+1)) for j in range(n)]
        for j,(w,b) in enumerate(zip(words,line),1):
            if w.isalpha() and lost.reason(w,b)=="Kept":
                clean[l,j]=(w,len(grid.eva_signs(w)),(int(b[4])-int(b[2]))/widths[p])
        lines[l]=(p,n)
        if all(b and b[7][:1].isdigit() and 0<=int(b[2])<int(b[4])<=widths[p] for b in line):
            if all(0<=int(b[2])-int(a[4])<70 for a,b in zip(line,line[1:])):
                plain[n].append(l)
    return sheets,widths,lines,plain,clean


def rows():
    sheets,widths,lines,plain,clean=layout()
    refs=collections.defaultdict(list)
    for (l,j),(w,n,y) in clean.items():
        for k in (w,n):
            refs[k].append((sheets[lines[l][0]],y))
    scores={}
    for (l,j),(w,n,y) in clean.items():
        p=lines[l][0]
        for kind,k in [("Spelling",w),("Length",n)]:
            pool=[v for sheet,v in refs[k] if sheet!=sheets[p]]
            if pool:
                scores[l,j,kind]=100*(y/np.mean(pool)-1)
        for direction,d in (("Space left",-1),("Space right",1)):
            if (l,j+d) not in clean:
                continue
            left,right=sorted([j,j+d])
            space=int(boxes[l,right][2])-int(boxes[l,left][4])
            if 0<=space<70:
                scores[l,j,direction]=100*space/widths[p]
    rng=np.random.default_rng(499)
    assert len(marks)==len(cards())
    selected=[r for r,m in zip(cards(),marks) if m=="s"]
    for group in ["53r","Others"]:
        sample=[r for r in selected if (r[0]=="f53r")== (group=="53r")]
        for role in ("Before","After","Start","End"):
            outside="Space left" if role in ("Before","End") else "Space right"
            for measure in ("Spelling","Length",outside):
                obs=[]
                mixed=np.zeros(5000)
                sources=set()
                for p,l,k,x,y,gap,n in sample:
                    assert lines[l]==(p,n)
                    j={"Before":k,"After":k+1,"Start":1,"End":n}[role]
                    if role in ("Start","End") and j in (k,k+1):
                        continue
                    if (l,j,measure) not in scores:
                        continue
                    candidates=[scores[t,j,measure] for t in plain[n] if sheets[lines[t][0]]!=sheets[p] and (t,j,measure) in scores]
                    if not candidates:
                        continue
                    sources.add(p)
                    obs.append(scores[l,j,measure])
                    mixed+=rng.choice(candidates,len(mixed))
                if not obs:
                    yield [group,role,measure,0,len(sample),0,*["-"]*5]
                    continue
                mixed/=len(obs)
                yield [group,role,measure,len(obs),len(sample)-len(obs),len(sources),np.mean(obs),
                       mixed.mean(),*np.quantile(mixed,[.025,.975]),int(sum(mixed<=np.mean(obs)+1e-8))]


if __name__=="__main__":
    if "--view" in sys.argv:
        display(Path(sys.argv[sys.argv.index("--view")+1]))
        sys.exit()
    with (grid.ROOT/"meaning/stem-words.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("group role measure used omitted pages actual avg low high below".split())
        for row in rows():
            row=[round(float(v),5) if isinstance(v,float) else v for v in row]
            wr.writerow(row)
            print(*row)
