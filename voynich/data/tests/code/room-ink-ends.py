"""Compare dark marks at line ends with the width of the boxes around them.

    python tools/room-ink-ends.py sources/corpora

For the English comparison use the 20-page George Washington collection from
CIIR at UMass Amherst under its research terms. Keep the archive private in
sources/ciir-gw. See V. Lavrenko, T. M. Rath and R. Manmatha, Holistic Word
Recognition for Handwritten Historical Documents, DIAL 2004, pp. 278–287.
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import re
import tarfile
import io
from PIL import Image

dots=importlib.import_module("room-dots")
N=5000


def english():
    path=grid.ROOT/"sources/ciir-gw/gw_20p_wannot.tgz"
    with tarfile.open(path) as t:
        def read(name):
            return t.extractfile("gw_20p_wannot/"+name).read().decode("latin1").splitlines()
        names=read("file_order.txt")
        words=iter(read("annotations.txt"))
        total=0
        assert len(names)==20
        for file in names:
            lines=defaultdict(list)
            boxes=read(file.replace(".tif","_boxes.txt"))
            for line in boxes[1:]:
                a,b,c,d,u,v=map(float,line.split())
                w=next(words)
                assert b>a
                lines[u,v].append((w,a,b,c,d))
                total+=1
            blob=t.extractfile("gw_20p_wannot/"+file).read()
            with Image.open(io.BytesIO(blob)) as im:
                image=np.asarray(im.convert("L"))
            yield file,image,[g for g in lines.values() if len(g)>=5 and
                        all(l[1]<r[1] for l,r in zip(g,g[1:]))]
        assert total==4860 and next(words,None) is None


def voynich():
    valid={p:x for p,x in dots.pages().items() if x[1]}
    assert len(valid)==31
    pos=dots.boxes.boxes(valid)
    data=defaultdict(list)
    for r in grid.read_voynich():
        p=r["page"]
        if p not in valid or r["unit"]!="P" or r["sequence"]:
            continue
        row=grid.words_of(r["body"],False)
        if len(row)<5:
            continue
        width=valid[p][3]
        g=[]
        for j,w in enumerate(row,1):
            box=pos[p].get((r["locus"],j))
            if box and w==box[0]:
                g.append((w,box[1]/width,box[2]/width,box[3],None))
        if len(g)==len(row) and all(l[1]<q[1] for l,q in zip(g,g[1:])):
            data[p].append(g)
    for p,lines in sorted(data.items()):
        _,_,path,width,height=valid[p]
        with Image.open(path) as im:
            assert im.size==(width,height)
            yield p,np.asarray(im.convert("L")),lines


def measure(image,box,rng):
    h,w=image.shape
    word,a,b,c,d=box
    x0,x1=round(a*w),round(b*w)
    if d is None:
        y=round(c)
        top,bottom=y-21,y+22
    else:
        y=round((c+d)*h/2)
        top,bottom=max(y-21,round(c*h)),min(y+22,round(d*h))
    if not (0<=x0<x1<=w and 0<=top<bottom<=h and x1-x0>16):
        return
    patch=image[top:bottom,x0:x1]
    dark,light=np.percentile(patch,[5,80])
    if light-dark<35:
        return
    ink=patch<(light+dark)/2
    clear=ink[:,[0,1,-2,-1]].sum(axis=0).max()<3
    x=np.nonzero(ink)[1]
    core=x[(x>=4)&(x<x1-x0-4)]
    if len(core)<60 or np.ptp(core)<10:
        return
    def span(u):
        lo,hi=np.percentile(u,[2,98])
        return hi-lo
    width=(b-a)*w
    noise=span(rng.uniform(size=len(x)))
    return clear,np.log([width,span(x),span(core),noise*width,noise])


def groups(image,rows,rng):
    margin=np.percentile([row[-1][2] for row in rows],90)-.05
    pool=defaultdict(list)
    for row in rows:
        for j,box in enumerate(row[1:],1):
            word=box[0]
            if re.fullmatch("[a-zA-Z]+",word):
                key="Inside" if j<len(row)-1 else "Full" if box[2]>=margin else "Short"
                pool[word].append((key,box))
    for items in pool.values():
        if not 0<sum(k=="Inside" for k,b in items)<len(items):
            continue
        vals=[]
        for key,box in items:
            v=measure(image,box,rng)
            if v is not None:
                vals.append((key,*v))
        yield vals


def compare(book,source,rng):
    tests=defaultdict(list)
    for page,image,rows in source():
        if not rows:
            continue
        for vals in groups(image,rows,rng):
            for test in ("Any","Clear"):
                kept=[(k,x) for k,c,x in vals if test=="Any" or c]
                mid=[i for i,(k,x) in enumerate(kept) if k=="Inside"]
                if not 0<len(mid)<len(kept):
                    continue
                values=np.array([x for k,x in kept])
                pos=np.tile(np.arange(len(kept)),(N+1,1))
                pos[1:]=rng.permuted(pos[1:],axis=1)
                base=values[pos[:,mid]].mean(axis=1)
                for i,(k,x) in enumerate(kept):
                    if k!="Inside":
                        shift=values[pos[:,i]]-base
                        for g in ("All",k):
                            tests[test,g].append((page,shift))
    for (test,g),items in tests.items():
        scores=np.mean([x for p,x in items],axis=0)
        for name,d in zip(("Box","Ink","Trim","Dots","Fixed"),scores.T):
            row=[book,test,g,name,len(set(p for p,x in items)),len(items),
                 d[0],100*np.expm1(d[0]),*np.quantile(d[1:],[.025,.5,.975]),N,
                 sum(d[1:]<=d[0]+1e-10),sum(abs(d[1:])>=abs(d[0])-1e-10)]
            yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def main():
    rng=np.random.default_rng(445)
    out=[]
    for book,func in (("Washington",english),("Voynich",voynich)):
        for row in compare(book,func,rng):
            out.append(row)
            if row[2]=="Full":
                print(*row)
    with (grid.ROOT/"meaning/room-ink-ends.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book edge group test pages n log percent low mid high tries below either".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
