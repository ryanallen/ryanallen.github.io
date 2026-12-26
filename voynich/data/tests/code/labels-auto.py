"""Can a wider window locate the tilt in fresh pairs?

    python tools/labels-auto.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import json
import numpy as np
from PIL import Image
import random
import re

prior=importlib.import_module("labels-slope")
cards=prior.cards
N=20000


def fresh():
    copies=cards.copies
    other={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"
           and r["hand"] in ("1","3","4","5") and r["page"] in copies.readers.t.DEV}
    listed=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    single={p for p in other if [r["page"] for r in listed if p in r["images"].split(";")]==[p]
            and any(r["page"]==p and r["images"]==p for r in listed)}
    assert "f84v" not in single
    coord=cards.boxes.boxes(single)
    texts=copies.copies(single)
    samples=defaultdict(lambda:defaultdict(list))
    for l in sorted(texts[0]):
        p=l.split(".")[0]
        lines=[grid.words_of(t.get(l,""),False) for t in texts]
        for i,w in enumerate(lines[0]):
            if not re.fullmatch("[a-z][ao]l",w) or not all(len(row)>i and row[i]==w for row in lines):
                continue
            b=coord[p].get((l,i+1))
            if b and b[0]==w:
                samples[p,w[0]][w[1]].append((p,l,i+1,w,round((b[1]+b[2])/2),round(b[3])))
    rng=random.Random(418)
    sample=[]
    for key,v in sorted(samples.items()):
        n=min(len(v["a"]),len(v["o"]))
        for a,b in zip(rng.sample(v["a"],n),rng.sample(v["o"],n)):
            k=len(sample)//2+1
            sample.extend([(k,*a),(k,*b)])
    return sample


def paths(sample):
    result={}
    items=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
    for p in sorted({r[1] for r in sample}):
        path,=list((grid.ROOT/"sources/yale/pages").glob("*-"+p+".jpg"))
        item=items[int(path.name[:3])-1]
        assert path.name[4:]==p+".jpg" and item["label"]["none"]==[p[1:]]
        result[p]=path
    return result


def patch(im,x,y):
    v=im[y-7:y+8,x-19:x+20]
    assert v.shape==(15,39)
    cutoff=np.percentile(v,[10,90]).mean()
    points=[]
    for i,row in enumerate(v[1:-1]):
        hits=np.flatnonzero(row<cutoff)
        if len(hits)>=2:
            points.append([i,hits[-1],hits[-1]-hits[0]+1])
    if len(points)<7:
        return None
    h,r,w=np.array(points).T
    h=h-h.mean()
    return np.array([h@r/(h@h),np.median(w)])


def measure(sample,manual):
    positions=defaultdict(list)
    for k,p,l,j,w,x,y in sample:
        positions[p].append((k,w[1],x if manual else x+10,y if manual else y+7))
    results=defaultdict(dict)
    for p,path in paths(sample).items():
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        for k,c,x,y in positions[p]:
            old=prior.patch(arr,x,y)
            v=[patch(arr,x,y+dy) for dy in (-4,-2,0,2,4)]
            tilts=[t[0] for t in v if t is not None]
            results[k][c]=(old[0] if old is not None else None,
                           np.median(tilts) if len(tilts)>=3 else None)
    return results


def main():
    rng=np.random.default_rng(418)
    rows=[]
    for name,group in [("Marked",list(dict.fromkeys(cards.deck()))),("Automatic",cards.choose()),("Fresh",fresh())]:
        data=measure(group,name=="Marked")
        for j,method in enumerate(("Center","Five heights")):
            diff=np.array([v["a"][j]-v["o"][j] for v in data.values() if None not in (v["a"][j],v["o"][j])])
            sums=rng.choice([-1,1],size=(N,len(diff)))@diff
            row=[name,method,len(data),len(diff),sum(diff>0),sum(diff==0),round(float(diff.mean()),6),
                 N,sum(sums>=diff.sum()-1e-9),sum(abs(sums)>=abs(diff.sum())-1e-9)]
            rows.append(row)
            print(*row)
    with (grid.ROOT/"meaning/labels-auto.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sample test offered used plus ties diff tries above either".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
