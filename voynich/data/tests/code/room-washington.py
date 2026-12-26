"""Compare same-word widths and spelling lengths at line ends in two collections.

    python tools/room-washington.py sources/corpora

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
                lines[u,v].append((w,a,b))
                total+=1
            yield file,[g for g in lines.values() if len(g)>=5 and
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
                g.append((w,box[1]/width,box[2]/width))
        if len(g)==len(row) and all(l[1]<q[1] for l,q in zip(g,g[1:])):
            data[p].append(g)
    yield from sorted(data.items())


def compare(book,pg,clean,steps,rng):
    widths=defaultdict(list)
    length=defaultdict(list)
    for page,rows in pg:
        if not rows:
            continue
        margin=np.percentile([g[-1][2] for g in rows],90)-.05
        middle=defaultdict(list)
        last=defaultdict(list)
        for row in rows:
            name="Full" if row[-1][2]>=margin else "Short"
            lengths=[]
            for i,(word,a,b) in enumerate(row[1:len(row)-steps],1):
                w=re.sub("^[^A-Za-z]+|[^A-Za-z]+$","",word) if clean else word
                size=len(grid.eva_signs(w)) if book=="Voynich" else len(w)
                end=i==len(row)-steps-1
                if not re.fullmatch("[a-zA-Z]+",w):
                    continue
                if not end:
                    middle[w].append(np.log(b-a))
                    lengths.append(size)
                else:
                    last[w].append((np.log(b-a),name))
                    if lengths:
                        for group in (name,"All"):
                            length[group].append(size-np.mean(lengths))
        for w,v in last.items():
            if w not in middle:
                continue
            vals=np.array([x for x,g in v]+middle[w])
            mix=np.tile(vals,(N+1,1))
            mix[1:]=rng.permuted(mix[1:],axis=1)
            change=mix[:,:len(v)]-mix[:,len(v):].mean(axis=1)[:,None]
            for j,(x,g) in enumerate(v):
                for name in (g,"All"):
                    widths[name].append((page,change[:,j]))
    for group,items in widths.items():
        diff=np.mean([v for p,v in items],axis=0)
        row=[book,"Trim" if clean else "Exact","Last" if not steps else "Before",group,
             len(length[group]),np.mean(length[group]),len(set(p for p,v in items)),len(items),
             diff[0],100*np.expm1(diff[0]),*np.quantile(diff[1:],[.025,.5,.975]),N,
             sum(diff[1:]<=diff[0]+1e-10),sum(abs(diff[1:])>=abs(diff[0])-1e-10)]
        yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def main():
    rng=np.random.default_rng(444)
    out=[]
    for book,func in (("Washington",english),("Voynich",voynich)):
        pg=list(func())
        print(book,len(pg),sum(len(g) for p,g in pg))
        for clean in (False,True) if book=="Washington" else (False,):
            for steps in (0,1):
                for row in compare(book,pg,clean,steps,rng):
                    out.append(row)
                    print(*row)
    with (grid.ROOT/"meaning/room-washington.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book rule word group lines length pages n log percent low mid high tries below either".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
