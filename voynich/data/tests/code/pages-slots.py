"""What count does a line position get when trading within a width group?

    python tools/pages-slots.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import json
from math import comb
import numpy as np

src=importlib.import_module("pages-faces")
lost=importlib.import_module("room-lost-words")
N=500


def load(keys):
    raw=lost.raw(keys)
    manifest=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))
    widths={}
    for p in sorted(keys):
        path,=(grid.ROOT/"sources/yale/pages").glob("*-"+p+".jpg")
        entry=manifest["items"][int(path.name[:3])-1]
        assert entry["label"]["none"]==[p[1:]],p
        widths[p]=entry["width"]
    lines=defaultdict(list)
    for r in grid.read_voynich():
        p=r["page"]
        if p not in keys or r["unit"]!="P" or r["sequence"]:
            continue
        ws=grid.words_of(r["body"],False)
        words=[w for w in ws if w.isalpha()]
        if not words:
            continue
        coords=[raw.get((r["locus"],j+1)) for j in range(len(ws))]
        bucket=-1
        if all(c and c[7][:1].isdigit() and 0<=int(c[2])<int(c[4])<=widths[p] for c in coords):
            if all(int(a[4])<=int(b[2]) for a,b in zip(coords,coords[1:])):
                bucket=int(10*(int(coords[-1][4])-int(coords[0][2]))/widths[p])
        total=-1
        ordered=all(c and c[7][:1].isdigit() and 0<=int(c[2])<int(c[4])<=widths[p] for c in coords)
        if ordered and all(int(a[2])<int(b[2]) for a,b in zip(coords,coords[1:])):
            total=int(10*sum(int(c[4])-int(c[2]) for c in coords)/widths[p])
        lines[p].append((r["locus"],len(words),sum(len(grid.eva_signs(w)) for w in words),
                        bucket,total if bucket!=-1 else -1,total))
    return lines



def rows():
    meta,words=src.src.sample()
    for group,watch in [("B",["f10v","f11r"]),("G",["f52r","f53r"])]:
        keys={p for p in meta if meta[p][:-1]==("1","A","H",group)}
        lines=load(keys)
        whole=[v for values in lines.values() for v in values]
        def match(r,k):
            return [a for a in whole if a[k]==r[k]]
        def avg(data):
            return np.mean([v[1] for v in data])
        for p in watch:
            summary=[]
            for r in lines[p]:
                name,n,signs,bucket,plain,loose=r
                same=match(r,3)
                means=[n,avg(whole),avg(same),avg(same) if bucket!=-1 else n,
                       avg(match(r,4)),avg(match(r,5))]
                summary.append(means)
                others=[x for x in same if x[0].split(".")[0]!=p]
                yield [name,bucket,plain,loose,len(same),*means,signs/n,
                       sum(v[2] for v in others)/sum(v[1] for v in others) if others else "-"]
            yield [p,"-","-","-","-",*np.sum(summary,axis=0),"-","-"]


def main():
    with (grid.ROOT/"meaning/pages-slots.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("line span width loose options book free bins fixed sum overlap signs other".split())
        for row in rows():
            values=[round(float(v),4) if isinstance(v,float) else v for v in row]
            w.writerow(values)
            print(*values)


if __name__=="__main__":
    main()
