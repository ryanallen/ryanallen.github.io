"""Compare checked line endings with the size of other words on the same line.

    python tools/room-same-line.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import math
import numpy as np
from statistics import median

eyes=importlib.import_module("room-all-eyes")
breaks=importlib.import_module("room-before-break")
N=2000


def book():
    groups,prior,items=eyes.split()
    source=prior.copy()
    for r in grid.read_tsv(grid.ROOT/"meaning/room-all-eyes.tsv"):
        if r["kind"]=="First":
            t=items[int(r["item"])]
            assert t[0].stem==r["file"] and t[2]==int(r["y"]) and t[3]==r["word"]
            source[t]=(int(r["width"]),r["choice"])
    found=0
    for p,arr,rows in eyes.src.voynich():
        lookup={(t[1],t[2],t[3]):source[t] for g in groups for t in g if t[0].stem.endswith("-"+p)}
        if not lookup:
            continue
        data=[]
        for row in rows:
            line=[]
            for w,a,b,y,_ in row:
                key=(round((a+b)*arr.shape[1]/2),round(y),w)
                obs=lookup.get(key)
                found+=int(obs is not None)
                line.append((w,len(grid.eva_signs(w)),a*arr.shape[1],b*arr.shape[1],obs))
            data.append(line)
        yield p,data,arr.shape[1]
    assert found==140


def fake(rng,noise,times):
    probs=1/np.arange(1,13)
    for i in range(times):
        words=rng.choice(12,512,p=probs/probs.sum())
        draw=(np.array(breaks.BASE)[words]*np.exp(rng.normal(0,noise,len(words)))).tolist()
        data=[]
        for row,gap in breaks.lines(words,draw,"Wrap"):
            x=0
            line=[]
            for w,width in row:
                line.append((w,round(breaks.BASE[w]),x,x+width,(width,"Clear")))
                x+=width+gap
            data.append(line)
        yield i,data,45

def scale(lines,i,target):
    sizes=defaultdict(list)
    names=defaultdict(list)
    units=[]
    for j,line in enumerate(lines):
        if i==j:
            continue
        for w,n,x,y,obs in line:
            if w!=target and n:
                sizes[n].append(y-x)
                names[w].append(y-x)
                units.append((y-x)/n)
    if not units:
        return
    unit=median(units)
    others=[]
    line=lines[i]
    gap=max(q[2]-v[3] for v,q in zip(line,line[1:]))
    for w,n,x,y,obs in line[1:-1]:
        if w!=target and n:
            pred=median(names.get(w) or sizes.get(n) or [unit*n])
            others.append(math.log((y-x)/pred))
    if len(others)>=3:
        return median(others),gap>2*unit


def candidates(lines,width):
    limit=np.percentile([row[-1][3] for row in lines],90)-.05*width
    pool=defaultdict(list)
    for i,line in enumerate(lines):
        for j,(w,n,x,y,obs) in enumerate(line):
            if j and obs and (j<len(line)-1 or y>=limit):
                pool[w].append((i,j==len(line)-1,obs))
    for word,group in pool.items():
        if len({v[1] for v in group})<2:
            continue
        factors={i:scale(lines,i,word) for i,_,_ in group}
        yield [(end,c,math.log(w),*factors[i]) for i,end,(w,c) in group if factors[i]]


def compare(samples,model,rng):
    results=defaultdict(lambda:np.zeros((N+1,2)))
    counts=defaultdict(int)
    pages=defaultdict(set)
    for p,lines,width in samples:
        for group in candidates(lines,width):
            for choice in (("Clear","All") if model=="Photos" else ("Clear",)):
                for gaps in (("Small","Any") if model=="Photos" else ("Small",)):
                    items=[v for v in group if (v[1]=="Clear" or choice=="All") and (gaps=="Any" or not v[4])]
                    n=sum(v[0] for v in items)
                    if not 0<n<len(items):
                        continue
                    items.sort(key=lambda v:not v[0])
                    val=np.array([[x,x-offset] for end,c,x,offset,large in items])
                    idx=np.tile(np.arange(len(items)),(N+1,1))
                    idx[1:]=rng.permuted(idx[1:],axis=1)
                    dif=val[idx[:,:n]].mean(axis=1)-val[idx[:,n:]].mean(axis=1)
                    results[choice,gaps]+=n*dif
                    counts[choice,gaps]+=n
                    pages[choice,gaps].add(p)
    for key,values in results.items():
        for kind,d in zip(("Alone","Adjusted"),(values/counts[key]).T):
            row=[model,*key,kind,len(pages[key]),counts[key],100*np.expm1(d[0]),
                 *list(100*np.expm1(np.quantile(d[1:],[.025,.5,.975]))),N,
                 sum(d[1:]<=d[0]+1e-9),sum(abs(d[1:])>=abs(d[0])-1e-9)]
            yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def main():
    rng=np.random.default_rng(454)
    rows=list(compare(book(),"Photos",rng))
    for noise in (.10,.20):
        rows.extend(compare(fake(rng,noise,250),"Wrap "+str(noise),rng))
    with (grid.ROOT/"meaning/room-same-line.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("model choice gaps test pages n percent low mid high tries below either".split())
        for row in rows:
            print(*row)
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
