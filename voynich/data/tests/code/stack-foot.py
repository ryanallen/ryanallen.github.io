"""Check the foot of the double loop on separate working pages.

    python tools/stack-foot.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

light=importlib.import_module("stack-light")
triples=light.triples
reader=triples.reader
boxes=triples.boxes
import random
from itertools import product

def cases():
    prior={p for p,w in importlib.import_module("stack-light-boxes").cases()}|{r[0] for r in light.ink.sample()+light.sample()}
    meta=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    valid={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"
           and r["page"] in reader.t.DEV and (r["hand"] in ("1","4","5") or r["currier"]=="A")
           and r["page"]!="f111v" and r["page"] not in prior}
    pages={p for p in valid if [r["page"] for r in meta if p in r["images"].split(";")]==[p]
           and any(r["page"]==p and r["images"]==p for r in meta)}
    pos=boxes.boxes(pages)

    def words(rows):
        return {r["locus"]:grid.words_of(r["body"],False) for r in rows if r["page"] in pages
                and r["unit"]=="P" and not r["sequence"]}
    z=words(grid.read_voynich())
    t=words(reader.read("IT2a-n.txt",pages))
    rf=words(reader.read("RF1b-e.txt",pages))
    pool=defaultdict(list)
    for l in sorted(set(z)&set(t)&set(rf)):
        p=l.split(".")[0]
        if not len(z[l])==len(t[l])==len(rf[l]):
            continue
        for j,(w,v,u) in enumerate(zip(z[l],t[l],rf[l]),1):
            if not w.endswith("dy") or w.count("d")!=1 or len(w)<3 or "?" in w:
                continue
            if w!=v or u.replace("@152","d")!=w:
                continue
            box=pos[p].get((l,j))
            if box and box[0]==w:
                pool[p,w].append((p,l,j,w,u,round(box[2]-0.35*(box[2]-box[1])),round(box[3])))
    return {k:g for k,g in pool.items() if len({v[4] for v in g})==2 and len({v[1] for v in g})>=2}



def sample():
    rng=random.Random(440)
    items=[]
    for key,g in sorted(cases().items()):
        choices=[(a,b) for a in g for b in g if a[1]!=b[1] and a[4]==a[3] and b[4]!=b[3]]
        items.extend(rng.choice(choices))
    rng.shuffle(items)
    return items


def main():
    data=sample()
    files=triples.paths([data])
    offsets=[[2,-4,23,-1,"Open"],[11,-2,31,5,"Closed"],[19,3,47,12,"Closed"],[39,-3,65,3,"Closed"],[-4,-3,23,4,"Closed"],[17,2,35,11,"Closed"],[19,-8,45,0,"Unclear"],[36,-5,61,0,"Unclear"]]
    groups=defaultdict(dict)
    out=[]
    assert len(data)==len(offsets)
    for p,path in files.items():
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        for i,((q,l,j,w,u,x,y),(a,b,c,d,gap)) in enumerate(zip(data,offsets),1):
            if q!=p:
                continue
            values=[int(light.ink.measure(arr,x+h,y+k)[1]) for h,k in ((a,b),(c,d))]
            groups[p,w]["@152" in u]=np.array(values+[{"Closed":0,"Open":1,"Unclear":np.nan}[gap]])
            out.append([i,l,j,u,x+a,y+b,x+c,y+d,gap,*values])
    print(*sorted(out),sep="\n")
    for i in range(3):
        ds=[(p,(v[True]-v[False])[i]) for (p,w),v in groups.items() if np.isfinite(v[True][i]-v[False][i])]
        if not ds:
            continue
        weights=np.array([1/sum(q==p for q,_ in ds) for p,_ in ds])
        v=np.array([t[1] for t in ds])
        signs=np.array(list(product([-1,1],repeat=len(v))))
        for wt in (np.ones(len(v)),weights):
            diff=wt*v
            print(i,v,diff.sum()/wt.sum(),sum(abs(signs@diff)>=abs(diff.sum())-1e-9),len(signs))
    with (grid.ROOT/"meaning/stack-foot.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("id line j word dx dy yx yy gap first last".split())
        w.writerows(sorted(out))


if __name__=="__main__":
    main()
