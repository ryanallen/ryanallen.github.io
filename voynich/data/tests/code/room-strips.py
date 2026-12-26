"""Compare gaps and ink widths using four strip sizes.

    python tools/room-strips.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import json
import numpy as np
from PIL import Image

dots=importlib.import_module("room-dots")
N=2000
settings=[(43,5),(31,5),(55,5),(43,9)]


def measure(image,a,b,y,height,n):
    h=height//2
    y=round(y)
    if a<23 or b-a<56 or b+23>=image.shape[1] or y<h or y+h>=image.shape[0]:
        return
    strip=image[y-h:y+h+1,a-23:b+24]
    dark,light=np.percentile(strip,[5,80])
    if light-dark<35:
        return
    ink=strip<(light+dark)/2
    quiet=ink.sum(axis=0)<=1
    def end(x):
        ok=np.flatnonzero(np.convolve(quiet[x-23:x+24].astype(int),np.ones(n),"valid")==n)+x-23+n//2
        if len(ok):
            return min(ok,key=lambda v:abs(v-x))
    left,right=end(23),end(b-a+23)
    if left is None or right is None:
        return
    col=np.nonzero(ink[:,left:right])[1]
    if len(col)<60 or np.ptp(col)<40:
        return
    return spread(col)[1],int(a-23+left),int(a-23+right)


def spread(x):
    a,b,c,d=np.percentile(x,[2,25,75,98])
    return c-b,d-a


def sample():
    valid=dots.pages()
    pos=dots.boxes.boxes(valid)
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
                    x=[measure(arr,a,b,y,*args) for args in settings]
                    if all(x):
                        kept[w].append((l,j,y>=mid,b-a,x,a,b,round(y)))
        yield p,s,old,file.name,{w:g for w,g in kept.items() if len({v[2] for v in g})==2}



def main():
    rng=np.random.default_rng(422)
    data=defaultdict(lambda:defaultdict(list))
    sizes=defaultdict(int)
    examples=defaultdict(list)
    for p,s,old,file,kept in sample():
        group="First" if old else "Others"
        scores=[]
        for w,g in kept.items():
            pairs=[(i,j) for i,v in enumerate(g) for j,t in enumerate(g) if v[2] and not t[2] and v[0]!=t[0]]
            if not pairs:
                continue
            v=np.array([[r[3],*[x[0] for x in r[4]]] for r in g])
            if not old:
                for i,j in pairs:
                    if min(v[i,1],v[j,1])<=0:
                        continue
                    a,b=np.log(v[i,:2]/v[j,:2])
                    if a*b==0:
                        continue
                    examples[a*b<0].append((abs(a-b),file,w,g[j],g[i]))
            a,b=np.array(pairs).T
            idx=np.tile(np.arange(len(v)),(N+1,1))
            idx[1:]=rng.permuted(idx[1:],axis=1)
            d=v[idx[:,a]]-v[idx[:,b]]
            scores.append(((d>0)+.5*(d==0)).mean(axis=1))
        if scores:
            data[group][s].append(np.mean(scores,axis=0))
            sizes[group]+=len(scores)
    rows=[]
    for name,group in data.items():
        bysheet=np.array([np.mean(v,axis=0) for v in group.values()])
        for i,(h,gap) in enumerate(settings,1):
            v=bysheet[:,:,0]-bysheet[:,:,i]
            delta=v.mean(axis=0)
            drops=(v[:,0].sum()-v[:,0])/(len(v)-1)
            x,y=bysheet[:,0,[0,i]].mean(axis=0)
            row=[name,h,gap,len(group),sum(map(len,group.values())),sizes[name],
                 x,y,delta[0],min(drops),max(drops),*np.quantile(delta[1:],[.025,.5,.975]),N,
                 sum(delta[1:]>=delta[0]-1e-9),sum(abs(delta[1:])>=abs(delta[0])-1e-9)]
            rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/room-strips.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group height gap sheets pages types box ink diff least most low mid high tries above either".split())
        w.writerows(rows)
    for score,file,w,a,b in sorted(examples[True],reverse=True)[:4]+sorted(examples[False])[:1]:
        print(json.dumps([file,w,*[[r[0],r[1],*r[5:],*r[4][0]] for r in (a,b)]]))


if __name__=="__main__":
    main()
