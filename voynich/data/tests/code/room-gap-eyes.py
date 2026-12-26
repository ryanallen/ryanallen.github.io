"""Read word widths on the scans where the wide gap search lost a comparison.

    python tools/room-gap-eyes.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import random
import re

ends=importlib.import_module("room-gap-ends")
src=ends.src


def selected():
    valid=src.dots.pages()
    for p,arr,rows in src.voynich():
        file=valid[p][2]
        limit=np.percentile([row[-1][2] for row in rows],90)-.05
        pool=defaultdict(list)
        for row in rows:
            for j,box in enumerate(row[1:],1):
                if re.fullmatch("[a-zA-Z]+",box[0]):
                    key="Inside" if j<len(row)-1 else "Full" if box[2]>=limit else "Short"
                    pool[box[0]].append((key,box))
        for word,g in pool.items():
            if not {"Inside","Full"}<={k for k,b in g}:
                continue
            items=[]
            for k,b in g:
                if k=="Short":
                    continue
                actual=ends.real(arr,b,43,23)
                if actual is None:
                    continue
                patch,width=actual
                def spread(n):
                    val=ends.span(patch,23,23+width,n,23)
                    return val[1] if val and val[1]>0 else None
                five,nine=spread(5),spread(9)
                if five:
                    x=round((b[1]+b[2])*arr.shape[1]/2)
                    y=round(b[3])
                    items.append((file,x,y,word,k,five,nine))
            inside=[t for t in items if t[4]=="Inside"]
            lost=[t for t in items if t[4]=="Full" and not (t[6] and any(a[6] for a in inside))]
            if inside and lost:
                yield inside+lost


def deck():
    rng=random.Random(448)
    records=[t for g in selected() for t in g]
    assert len(records)==55
    ids=list(range(len(records)))
    cards=[(i,"First") for i in ids]+[(i,"Repeat") for i in rng.sample(ids,8)]
    cards.extend((i,"Drawn") for i in (57,92,118,145,178))
    rng.shuffle(cards)
    for i,k in cards:
        x=220+rng.randint(-12,12)
        if k=="Drawn":
            yield i,k,x-i//2,0,None
        else:
            t=records[i]
            yield i,k,t[1]-x,t[2],t


def pictures():
    return [(t[0].resolve().as_uri() if t else "",a,y,0 if t else i) for i,k,a,y,t in deck()]

def evaluate():
    guesses="160-304 121-310 106-285 134-307 144-334 163-283 162-283? 24-232? 185-233 113-281? 155-283 159-252? 142-293 195-251 153-273? 127-272? 150-292 150-285 173-228 142-286? 148-280 153-295? 175-302 154-329 153-295 194-308 133-266 149-282 166-258 149-309 180-294 129-301 207-321? 160-303 249-397? 136-281 157-303? 205-296 204-261 187-240 135-269? 158-271 134-286 166-275 130-315 145-270 130-280? 213-263 205-321? 149-295 166-271 133-290 134-318 169-287 161-282 186-268? 215-269 123-299 184-339 153-281 192-314? 154-288 157-273 140-318 193-319? 132-305 117-315 160-281".split()
    items=list(deck())
    assert len(guesses)==len(items)==68
    first={}
    out=[]
    pool=defaultdict(list)
    for j,((i,k,a,y,t),guess) in enumerate(zip(items,guesses),1):
        l,r=map(int,guess.rstrip("?").split("-"))
        if k=="First":
            first[i]=r-l
    for j,((i,k,a,y,t),guess) in enumerate(zip(items,guesses),1):
        l,r=map(int,guess.rstrip("?").split("-"))
        sure=not guess.endswith("?")
        if t:
            file,x,y,w,pos,auto,nine=t
            ref=file.stem
            delta=r-l-first[i] if k=="Repeat" else "-"
            if k=="First":
                pool[ref,w].append((sure,pos,r-l,auto))
        else:
            ref=w=pos=auto="-"
            delta=r-l-i
        row=[k,j,i,ref,a,y,w,pos,"Clear" if sure else "Unsure",l,r,r-l,auto,delta]+["-"]*5
        out.append(row)
        if k!="First" or (t and not l<=x-a<=r):
            print(*row[:14])
    assert len(pool)==18
    rng=np.random.default_rng(448)
    for rule in ("Clear","All"):
        data=[]
        for g in pool.values():
            end=[v for v in g if v[1]=="Full" and (v[0] or rule=="All")]
            inside=[v for v in g if v[1]=="Inside" and (v[0] or rule=="All")]
            if end and inside:
                assert len(end)==1
                m=np.log([v[2:] for v in end+inside])
                idx=np.tile(np.arange(len(m)),(5001,1))
                idx[1:]=rng.permuted(idx[1:],axis=1)
                data.append(m[idx[:,0]]-m[idx[:,1:]].mean(axis=1))
        for name,v in zip(("Eye","Machine"),np.mean(data,axis=0).T):
            scores=[len(data),100*np.expm1(v[0]),5000,sum(v[1:]<=v[0]+1e-9),
                    sum(abs(v[1:])>=abs(v[0])-1e-9)]
            row=[name]+["-"]*7+[rule]+["-"]*5+scores
            print(*row)
            out.append(row)
    return out


def main():
    rows=evaluate()
    with (grid.ROOT/"meaning/room-gap-eyes.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind card item file origin y word place choice left right width auto change n percent tries below either".split())
        for row in rows:
            w.writerow([round(float(x),6) if isinstance(x,float) else x for x in row])
    print(len(rows))


if __name__=="__main__":
    main()
