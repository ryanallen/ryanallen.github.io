"""Check whether the ink of the lower word is wider inside the boxes.

    python tools/room-dots.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import json
import numpy as np
from PIL import Image

down=importlib.import_module("room-down")
boxes=importlib.import_module("stack-boxes")
N=2000


def pages():
    meta=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    allowed={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    items=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
    valid={}
    for p,s,h,old,groups in down.source():
        if sum(map(len,groups))<20 or len({r[0] for g in groups for r in g})<12:
            continue
        assert p in allowed
        assert [r["page"] for r in meta if p in r["images"].split(";")]==[p]
        assert [r["images"] for r in meta if r["page"]==p]==[p]
        file,=list((grid.ROOT/"sources/yale/pages").glob("*-"+p+".jpg"))
        item=items[int(file.name[:3])-1]
        assert file.name[4:]==p+".jpg" and item["label"]["none"]==[p[1:]]
        valid[p]=(s,old,file,item["width"],item["height"])
    return valid


def measure(image,a,b,y):
    y=round(y)
    if a<23 or b-a<56 or b+23>=image.shape[1] or y<21 or y+21>=image.shape[0]:
        return
    strip=image[y-21:y+22,a-23:b+24]
    dark,light=np.percentile(strip,[5,80])
    if light-dark<35:
        return
    ink=strip<(light+dark)/2
    quiet=ink.sum(axis=0)<=1
    def end(x):
        ok=np.flatnonzero(np.convolve(quiet[x-23:x+24].astype(int),np.ones(5),"valid")==5)+x-21
        if len(ok):
            return min(ok,key=lambda v:abs(v-x))
    left,right=end(23),end(b-a+23)
    if left is None or right is None:
        return
    col=np.nonzero(ink[:,left:right])[1]
    if len(col)<60 or np.ptp(col)<40:
        return
    return col


def spread(x):
    a,b,c,d=np.percentile(x,[2,25,75,98])
    return c-b,d-a


def sample():
    valid=pages()
    pos=boxes.boxes(valid)
    lines={r["locus"]:grid.words_of(r["body"],False) for r in grid.read_voynich()
           if r["page"] in valid and r["unit"]=="P" and not r["sequence"]}
    for p,(s,old,file,width,height) in valid.items():
        pool=defaultdict(list)
        for (l,j),(w,a,b,y) in pos[p].items():
            if l in lines and 1<j<len(lines[l]) and lines[l][j-1]==w:
                pool[w].append((a,b,y,l,j))
        mid=np.mean(np.percentile([i[2] for g in pool.values() for i in g],[10,90]))
        kept=defaultdict(list)
        with Image.open(file) as im:
            assert im.size==(width,height)
            arr=np.asarray(im.convert("L"))
            for w,v in sorted(pool.items()):
                if len({r[2]>=mid for r in v})<2:
                    continue
                for a,b,y,l,j in v:
                    x=measure(arr,a,b,y)
                    if x is not None:
                        kept[w].append((l,j,y>=mid,b-a,x))
        yield p,s,old,{w:g for w,g in kept.items() if len({v[2] for v in g})==2}


def compare(g,rng):
    width=np.median([v[3] for v in g])
    vals=[]
    for l,j,lower,w,x in g:
        dots=rng.uniform(size=len(x))
        vals.append([w,*spread(x),*spread(dots*w),*spread(dots*width)])
    vals=np.array(vals)
    pairs=[(i,j) for i,v in enumerate(g) for j,t in enumerate(g) if v[2] and not t[2] and v[0]!=t[0]]
    if not pairs:
        return
    i,j=np.array(pairs).T
    idx=np.tile(np.arange(len(vals)),(N+1,1))
    idx[1:]=rng.permuted(idx[1:],axis=1)
    d=vals[idx[:,i]]-vals[idx[:,j]]
    return ((d>0)+.5*(d==0)).mean(axis=1)


def main():
    data=defaultdict(lambda:defaultdict(list))
    sizes=defaultdict(int)
    rng=np.random.default_rng(421)
    for p,s,old,kept in sample():
        tests=[score for g in kept.values() if (score:=compare(g,rng)) is not None]
        if tests:
            for key in ("First" if old else "Others","Together"):
                data[key][s].append(np.mean(tests,axis=0))
                sizes[key]+=len(tests)
    rows=[]
    for key,groups in data.items():
        scores=np.array([np.mean(values,axis=0) for values in groups.values()])
        for name,v in zip(("Box","Ink 50","Ink 96","Dots 50","Dots 96","Fixed 50","Fixed 96"),scores.mean(axis=0).T):
            row=[key,name,len(groups),sum(map(len,groups.values())),sizes[key],v[0],
                 *np.quantile(v[1:],[.025,.5,.975]),N,sum(v[1:]>=v[0]-1e-9)]
            rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/room-dots.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sample test sheets pages types score low mid high tries above".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
