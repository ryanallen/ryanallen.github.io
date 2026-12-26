"""Swap one edge at a time on the same word images and on rows of stripes.

    python tools/room-one-edge.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

ends=importlib.import_module("room-gap-ends")
stripes=importlib.import_module("room-gap-pairs")


def spans(strip,a,b,l,r):
    def shade(view):
        dark,light=np.percentile(view,[5,80])
        return (dark+light)/2
    ink=strip<shade(strip[:,a-23:b+24])
    quiet=ink.sum(axis=0)<=1
    def gap(x):
        starts=np.flatnonzero(np.convolve(quiet[x-23:x+24].astype(int),np.ones(5),"valid")==5)
        if len(starts):
            return min(starts+x-21,key=lambda v:abs(v-x))
    u,v=gap(a),gap(b)
    if u is None or v is None:
        return
    def measure(x,y,reset=False):
        area=strip[:,x:y]
        pix=area<shade(area) if reset else ink[:,x:y]
        col=np.nonzero(pix)[1]
        if len(col)>1:
            return np.percentile(col,98)-np.percentile(col,2)
    vals=[measure(u,v),measure(l,v),measure(u,r),measure(l,r),measure(l,r,True)]
    if all(vals):
        return np.array(vals)


def sample(rng):
    reviewed={int(r["card"]):r for r in grid.read_tsv(grid.ROOT/"meaning/room-gap-check.tsv")
              if r["kind"]=="View"}
    inputs=defaultdict(list)
    widths=defaultdict(list)
    for r in grid.read_tsv(grid.ROOT/"meaning/room-gap-eyes.tsv"):
        if r["kind"]!="First":
            continue
        j=int(r["card"])
        record=reviewed[j]
        assert record["file"]==r["file"] and record["word"]==r["word"]
        p=r["file"].split("-")[1]
        x=int(r["origin"])
        l,t=[x+int(record[k]) for k in ("left","right")]
        widths[p,r["word"]].append(t-l)
        inputs[p].append((j,r,record,l,t))
    n=0
    for p,arr,rows in ends.src.voynich():
        if p not in inputs:
            continue
        for j,r,record,l,t in inputs[p]:
            y=int(r["y"])
            w=r["word"]
            matches=[b for row in rows for b in row if b[0]==w and round(b[3])==y
                     and abs(round((b[1]+b[2])*arr.shape[1]/2)-int(r["origin"])-220)<=12]
            box,=matches
            a,b=[round(k*arr.shape[1]) for k in box[1:3]]
            real=arr[y-21:y+22]
            vals=spans(real,a,b,l,t)
            assert vals is not None and abs(vals[0]-float(record["auto"]))<.001
            assert abs(vals[-1]-float(record["base"]))<.001
            n+=1
            yield p,w,j,record,"Photo",vals
            size=round(np.median(widths[p,w]))
            start=round((l+t-size)/2)
            for gap in (5,11):
                arr2=np.full(real.shape,220,dtype=np.uint8)
                arr2[:,start:start+size]=stripes.marks((43,size),size,gap,rng)
                v=spans(arr2,a,b,start,start+size)
                if v is not None:
                    yield p,w,j,record,"Gap "+str(gap),v
    assert n==55


def main():
    rng=np.random.default_rng(451)
    pool=defaultdict(lambda:defaultdict(list))
    for p,w,j,r,model,v in sample(rng):
        for k in ("All","Clear","Omit three"):
            if k!="All" and r["choice"]!="Clear":
                continue
            if k=="Omit three" and j in (31,38,59):
                continue
            x=list(v)+[v[3] if j in (31,38,59) else v[0],
                       v[3] if r["place"]=="Full" else v[0],
                       v[0] if r["place"]=="Full" else v[3]]
            pool[model,k][p,w].append((r["place"],np.log(x)))
    rows=[]
    for (model,k),groups in pool.items():
        scores=[]
        for items in groups.values():
            items.sort(key=lambda v:v[0])
            if items[0][0]=="Full" and items[-1][0]=="Inside":
                assert items[1][0]=="Inside"
                mat=np.array([v for place,v in items])
                scores.append(mat[0]-mat[1:].mean(axis=0))
        if not scores:
            continue
        delta=np.mean(scores,axis=0)
        for key,value in zip(("Neither","Left","Right","Both","Shade too","Three","Ends","Inside"),delta):
            row=[model,k,key,len(scores),round(value,6),round(100*np.expm1(value),6)]
            rows.append(row)
            if k=="Clear" or model=="Photo":
                print(*row)
    with (grid.ROOT/"meaning/room-one-edge.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("model group change n log percent".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
