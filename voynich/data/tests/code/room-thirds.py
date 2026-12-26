"""Compare widths of repeated words across thirds of the writing.

    python tools/room-thirds.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

strips=importlib.import_module("room-strips")
N=2000


def sample():
    valid=strips.dots.pages()
    pos=strips.dots.boxes.boxes(valid)
    lines={r["locus"]:grid.words_of(r["body"],False) for r in grid.read_voynich()
           if r["page"] in valid and r["unit"]=="P" and not r["sequence"]}
    pars=defaultdict(dict)
    for r in grid.read_voynich():
        if r["page"] in valid and r["unit"]=="P":
            d=pars[r["page"]]
            d[r["locus"]]=max(d.values(),default=0)+int(r["start"])
    for p,(s,old,file,width,height) in valid.items():
        if not old:
            continue
        d=pars[p]
        ends={l for l,k in d.items() if k in (min(d.values()),max(d.values()))}
        tail=set(list(d)[-2:])
        pool=defaultdict(list)
        for (l,j),(w,a,b,y) in pos[p].items():
            if l in lines and 1<j<len(lines[l]) and lines[l][j-1]==w:
                pool[w].append((a,b,y,l,j))
        lo,hi=np.percentile([i[2] for g in pool.values() for i in g],[10,90])
        def third(y):
            return min(2,max(0,int(3*(y-lo)/(hi-lo))))
        kept=defaultdict(list)
        with Image.open(file) as im:
            assert im.size==(width,height)
            arr=np.asarray(im.convert("L"))
            for w,v in sorted(pool.items()):
                if len({third(r[2]) for r in v})<2:
                    continue
                for a,b,y,l,j in v:
                    base=strips.measure(arr,a,b,y,43,5)
                    if not base:
                        continue
                    u,v=pos[p].get((l,j-1)),pos[p].get((l,j+1))
                    if not u or not v or not u[1]+u[2]<a+b<v[1]+v[2]:
                        continue
                    t=(a+b-u[1]-u[2])/(v[1]+v[2]-u[1]-u[2])
                    center=u[3]+t*(v[3]-u[3])
                    other=strips.measure(arr,a,b,center,43,5)
                    if other:
                        kept[w].append((l,third(y),base[0],other[0],l in ends,l in tail))
        yield p,s,old,kept



def scores(g,rng):
    if len({r[1] for r in g})<2:
        return
    sizes=np.array([v[2:4] for v in g])
    ids=np.tile(np.arange(len(g)),(N+1,1))
    ids[1:]=rng.permuted(ids[1:],axis=1)
    v=sizes[ids]
    fake=v[:,:,1]*(1+.1*np.array([r[5] for r in g]))
    measures=np.concatenate([v,fake[:,:,None]],axis=2)
    pieces=[]
    for a,b,name in [(0,1,"Top to middle"),(1,2,"Middle to bottom"),(0,2,"Top to bottom")]:
        pairs=[(i,j) for i,r in enumerate(g) for j,t in enumerate(g) if r[1]==b and t[1]==a and r[0]!=t[0]]
        if pairs:
            i,j=np.array(pairs).T
            diff=measures[:,i]-measures[:,j]
            wins=((diff>0)+.5*(diff==0)).mean(axis=1)
            yield name,wins
            pieces.append((name,wins))
    if len(pieces)==3:
        for name,wins in pieces:
            yield name+" matched",wins
        yield "Later minus earlier",pieces[1][1]-pieces[0][1]


def main():
    rng=np.random.default_rng(432)
    data=defaultdict(lambda:defaultdict(list))
    sizes=defaultdict(int)
    for p,s,old,groups in sample():
        for remove in (False,True):
            results=defaultdict(list)
            for g in groups.values():
                for name,v in scores([r for r in g if not (remove and r[4])],rng):
                    results[name].append(v)
            for name,items in results.items():
                key="Inner paragraphs" if remove else "All",name
                data[key][s].append(np.mean(items,axis=0))
                sizes[key]+=len(items)
    rows=[]
    for key,sheets in sorted(data.items()):
        box,line,fake=np.mean([np.mean(v,axis=0) for v in sheets.values()],axis=0).T
        for name,v in (("Neighbors",line),("Original",box)):
            row=[*key,name,len(sheets),sum(map(len,sheets.values())),sizes[key],
                 v[0],*np.quantile(v[1:],[.025,.5,.975]),N,sum(v[1:]>=v[0]-1e-9),sum(v[1:]<=v[0]+1e-9)]
            if name=="Neighbors":
                row.extend([np.median(fake[1:]),sum(fake[1:]>=v[0]-1e-9)])
            else:
                row.extend(["-","-"])
            rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            if name=="Neighbors":
                print(*rows[-1])
    with (grid.ROOT/"meaning/room-thirds.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group test method sheets pages types score low mid high tries above below fake higher".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
