"""Compare the same round letter with a longer or shorter word ending."""
import collections
import csv
import grid
import importlib
import mmap
import numpy as np
import re

triples=importlib.import_module("stack-triples")


def eligible():
    meta=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    return {r["page"]:r["hand"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"
            and r["hand"] in ("1","2","3") and r["page"]!="f111v" and r["page"] in triples.reader.t.DEV
            and [v["page"] for v in meta if r["page"] in v["images"].split(";")]==[r["page"]]
            and any(v["page"]==r["page"] and v["images"]==r["page"] for v in meta)}


def read(pages,file):
    assert pages and set(pages)<=set(eligible())
    pat=rb"(?m)^(?:"+b"|".join(re.escape(p.encode()) for p in sorted(pages))+rb")\t[^\r\n]*"
    with (grid.ROOT/"glyphs"/file).open("rb") as f:
        head=f.readline().decode().strip().split("\t")
        with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
            for row in re.finditer(pat,m):
                yield dict(zip(head,row[0].decode().split("\t")))

def candidates():
    pages={p:h for p,h in eligible().items() if h in ("2","3")}
    boxes=triples.boxes.boxes(pages)
    letters=collections.defaultdict(list)
    for r in read(pages,"letters.tsv"):
        letters[r["locus"]].append((r["eva"],float(r["x0"]),float(r["x1"]),float(r["score"])))
    z={r["locus"]:grid.words_of(r["body"],False) for r in grid.read_voynich()
       if r["page"] in pages and r["unit"]=="P" and not r["sequence"]}
    result=collections.defaultdict(list)
    for p,book in boxes.items():
        for (l,j),(word,a,b,y) in book.items():
            if not re.fullmatch("qokee?d?y",word) or l not in z or not 1<j<len(z[l]) or z[l][j-1]!=word:
                continue
            left,right=book.get((l,j-1)),book.get((l,j+1))
            if not left or not right:
                continue
            seq=letters[l]
            spell="".join(r[0] for r in seq)
            if spell!="".join(z[l]):
                continue
            i=sum(map(len,z[l][:j-1]))
            _,lo,hi,s=seq[i+1]
            x=(lo+hi)/2
            if not a<x<b or s>2 or x<left[2] or x>right[1]:
                continue
            u,v=(left[1]+left[2])/2,(right[1]+right[2])/2
            other=left[3]+(x-u)*(right[3]-left[3])/(v-u)
            result[p].append((l,j,word,x,y,other,lo,hi,len(z[l])))
    return result

from scipy import ndimage
from PIL import Image


def hole(arr,row,fraction):
    l,j,w,x,y,other,lo,hi,n=row
    xi,yi=round(x),round(y)
    clip=arr[yi-35:yi+36,xi-24:xi+25]
    if clip.shape!=(71,49):
        return
    dark,paper=np.percentile(clip,[8,90])
    if paper-dark<30:
        return
    ink=clip<(dark+fraction*(paper-dark))
    labels,num=ndimage.label(~ink)
    choices=[]
    for k,(a,b) in enumerate(ndimage.find_objects(labels),1):
        if a.start==0 or a.stop==71 or b.start==0 or b.stop==49:
            continue
        h=a.stop-a.start
        u=b.stop-b.start
        if not (3<=h<=26 and 3<=u<=28 and (labels[a,b]==k).sum()>=12):
            continue
        dx=(b.start+b.stop-1)/2-24
        dy=(a.start+a.stop-1)/2-35
        if abs(dx)>10 or abs(dy)>20:
            continue
        mid=round(dx)+24
        yy=np.nonzero(ink[:,mid-2:mid+3])[0]-35
        yy=yy[abs(yy-dy)<=20]
        if not len(yy) or yy.min()>=dy or yy.max()<=dy:
            continue
        choices.append((dx*dx+dy*dy*.15,h,yi+dy-other,yy.max()-yy.min()+1))
    if choices:
        return min(choices)[1:]


def observations():
    data=candidates()
    files=triples.paths([[(p,) for p in data]])
    assert set(files)==set(data)<=set(eligible())
    result=[]
    for p,path in sorted(files.items()):
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        for row in data[p]:
            l,j,w,x,y,other,lo,hi,n=row
            for level in (.50,.42,.58):
                values=hole(arr,row,level)
                if values:
                    result.append((p,l,j,w,int(3*(j-.5)/n),level,*values))
    return result


def counts(rows):
    meta=eligible()
    for hand in ("2","3"):
        for cutoff in (.5,.42,.58):
            store=collections.defaultdict(list)
            for p,l,j,w,pos,level,*v in rows:
                if meta[p]==hand and level==cutoff:
                    store[p,w.endswith("dy"),pos].append((int("ee" in w),v))
            rng=np.random.default_rng(191)
            pages=collections.defaultdict(list)
            counts=np.zeros(2,dtype=int)
            for (p,ending,pos),group in sorted(store.items()):
                a=np.array([u for u,_ in group])
                if not np.ptp(a):
                    continue
                counts+=np.bincount(a)
                vals=np.array([v for _,v in group])
                mask=np.tile(a,(10001,1))
                mask[1:]=rng.permuted(mask[1:],axis=1)
                effect=(mask/a.sum()-(1-mask)/(len(a)-a.sum()))@vals
                pages[p].append(effect)
            assert pages
            v=np.mean([np.mean(g,axis=0) for g in pages.values()],axis=0)
            maxz=(abs(v)/np.maximum(1e-10,v[1:].std(axis=0))).max(axis=1)
            for m,label in enumerate(("Opening height","Center below line","Ink height")):
                scores=v[:,m]
                z=abs(scores[0])/max(1e-10,scores[1:].std())
                yield [hand,cutoff,label,len(pages),*counts,scores[0],*np.quantile(scores[1:],[.025,.975]),
                       sum(abs(scores[1:])>=abs(scores[0])-1e-10),sum(maxz[1:]>=z-1e-10)]


if __name__=="__main__":
    im=np.full((81,81),225,dtype=np.uint8)
    im[28:53,28:53]=70
    im[34:47,34:47]=225
    trial=("line",3,"qokedy",40,40,38,30,50,5)
    assert hole(im,trial,.5)==(13,2,25)
    assert hole(im[:,::-1],trial,.5)==(13,2,25)
    im[28:41,40]=225
    assert hole(im,trial,.5) is None
    data=observations()
    print(collections.Counter(r[5] for r in data))
    with (grid.ROOT/"meaning/round-height.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("hand level measure pages short long gap low high asfar any".split())
        for row in counts(data):
            row=[round(float(x),5) if isinstance(x,float) else x for x in row]
            wr.writerow(row)
            if row[1]==.5:
                print(*row)
