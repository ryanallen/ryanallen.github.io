"""Check two measured gaps on the front of 53 using other leaves as donors.

    python tools/pages-stem.py sources/corpora
"""
import csv
from collections import defaultdict
import grid
import importlib
import json
import numpy as np

src=importlib.import_module("pages-estimate")
lost=src.src.lost
N=5000


def widths(pages):
    base=grid.ROOT/"sources/yale"
    manifest=json.loads((base/"manifest.json").read_text(encoding="utf8"))
    w={}
    for p in sorted(pages):
        path,=(base/"pages").glob("*-"+p+".jpg")
        item=manifest["items"][int(path.name[:3])-1]
        assert item["label"]["none"]==[p[1:]]
        w[p]=item["width"]
    sample=defaultdict(list)
    target=[]
    raw=lost.raw(pages)
    for r in grid.read_voynich():
        p=r["page"]
        if p not in pages or r["unit"]!="P" or r["sequence"]:
            continue
        for j,word in enumerate(grid.words_of(r["body"],False),1):
            box=raw.get((r["locus"],j))
            if not word.isalpha() or lost.reason(word,box)!="Kept":
                continue
            size=len(grid.eva_signs(word))
            length=100*(int(box[4])-int(box[2]))/w[p]
            if p=="f53r":
                target.append((int(r["locus"].split(".")[1]),size,length))
            elif p!="f53v":
                sample[size].append(length)
    return target,sample


def rows():
    group=src.data()["1","A"]
    for test in ("Original","Ruler","Wider"):
        bins=iter([-1,-1] if test=="Original" else [5,5] if test=="Ruler" else [6,5])
        subset=[(p,next(bins) if p=="f53r" and b==-1 else b,k) for p,b,k in group]
        assert next(bins,None) is None
        row,=[r for r in src.estimates(subset,np.random.default_rng(495)) if r[:2]==["Book","f53r"]]
        yield [test,"Page",row[4],row[6],row[2],row[3],"-","-"]
    pages={"f53r"}
    for label,lines in [("ZL",grid.read_voynich()),("IT",lost.readers.read("IT2a-n.txt",pages)),
                        ("RF",lost.readers.read("RF1b-e.txt",pages))]:
        data=[r for r in lines if r["page"]=="f53r" and r["unit"]=="P" and not r["sequence"]]
        assert len(data)==9
        for r in data:
            closed=grid.words_of(r["body"],False)
            opened=grid.words_of(r["body"],True)
            yield [label,r["locus"],len(closed),len(opened),sum(w.isalpha() for w in closed),
                   len(closed)-sum(w.isalpha() for w in closed),"-","-"]
    rng=np.random.default_rng(498)
    target,pool=widths({p for p,b,k in group})
    print("Matched boxes",len(target))
    for place,keep in [("Page",range(1,10)),("Stem",range(5,9)),("Other",[1,2,3,4,9])]:
        subset=[(k,v) for j,k,v in target if j in keep and pool[k]]
        actual=sum(v for k,v in subset)
        control=np.sum([rng.choice(pool[k],N) for k,v in subset],axis=0)
        yield ["Width",place,actual,control.mean(),len(subset),
               sum(j in keep for j,k,v in target)-len(subset),N,sum(control<=actual+1e-10)]


def main():
    with (grid.ROOT/"meaning/pages-stem.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("test place observed comparison n omitted tries below".split())
        for row in rows():
            values=[round(float(v),6) if isinstance(v,float) else v for v in row]
            w.writerow(values)
            if row[0] not in ("ZL","IT","RF") or row[1].endswith((".7",".8")):
                print(*values)


if __name__=="__main__":
    main()
