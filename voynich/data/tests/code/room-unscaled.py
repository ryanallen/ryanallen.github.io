"""Compare lines in the original box measurements and the fitted ones.

    python tools/room-unscaled.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from collections import defaultdict

halves=importlib.import_module("room-halves")
orig=importlib.import_module("room-original")


def source():
    use={l:(p,src) for src,part,p,l,*_ in halves.others.samples()}
    pages={p for p,src in use.values()}
    coords=halves.ink.b.boxes(pages)
    for p in sorted(pages):
        text=(grid.TEXT/(p+".txt")).read_text(encoding="utf8")
        lines={r["locus"]:grid.words_of(r["body"],False) for r in grid.read_page(p,text,{}) if r["unit"]=="P"}
        matched=defaultdict(list)
        for (l,j),(width,strict) in orig.original(p,lines,coords[p]).items():
            if l not in use or j<=1 or j>=len(lines[l]):
                continue
            w=lines[l][j-1]
            pos=coords[p][l,j]
            count=len(halves.ink.b.edge.signs({"body":w}))
            if not count or width<=0:
                continue
            matched[l].append((w,count,j-2,len(lines[l])-2,pos[2]-pos[1],width))
        keep=[(l,v) for l,v in matched.items() if len(v)>=6]
        if keep:
            yield use[keep[0][0]][1],p,keep


def convert(data,rule):
    scale=np.median([x/y for l,row in data for w,n,j,m,x,y in row])
    out=[]
    for l,row in data:
        words=[]
        for w,n,j,m,x,y in row:
            width={"Fitted":x,"Original":y,"Rounded":round(y*scale)}[rule]
            words.append((w,np.log(width/n),j%2,int(2*j>=m)))
        out.append((l,words))
    return out


def main():
    data=list(source())
    rows=[]
    for rule in ("Fitted","Original","Rounded"):
        groups=defaultdict(list)
        rng=np.random.default_rng(406)
        for src,p,raw in data:
            for split,adjust,n,scores in halves.page(convert(raw,rule),rng):
                for name in (src,"Both"):
                    groups[name,split,adjust].append((n,scores))
        for key,items in sorted(groups.items()):
            a,b,c=np.sum([v for n,v in items],axis=0)
            cor=c/np.sqrt(a*b)
            assert np.isfinite(cor).all()
            row=[rule,*key,len(items),sum(n for n,v in items),cor[0],halves.N]
            for v in np.split(cor[1:],3):
                row.extend([np.median(v),sum(v>=cor[0]-1e-10)])
            rows.append([round(float(x),5) if isinstance(x,float) else x for x in row])
            if key[0]=="Both":
                print(*rows[-1])
    with (grid.ROOT/"meaning/room-unscaled.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("source group split rule pages lines score tries mix high shared higher apart above".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
