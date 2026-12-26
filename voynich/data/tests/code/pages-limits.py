"""Check both tails and the cost of keeping fifty words per page.

    python tools/pages-limits.py sources/corpora
"""
from math import comb
from collections import Counter,defaultdict
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("pages-faces")
N=500


def exchange(rng,pages,lines,method,size):
    units=[]
    sizes=[]
    for p in pages:
        words=[w for line in lines[p] for w in line]
        values={"Words":[[w] for w in words],"Lines":lines[p],"Pages":[words],"Book":[words]}[method]
        units.extend(values)
        sizes.append(len(values))
    lengths=np.array(list(map(len,units)))
    starts=np.cumsum([0]+sizes[:-1])
    retries=0
    done=0
    samples=[]
    while done<N:
        order=np.tile(np.arange(len(units)),(N-done,1))
        if method!="Book":
            order=rng.permuted(order,axis=1)
        good=(np.add.reduceat(lengths[order],starts,axis=1)>=size).all(axis=1)
        samples.append(order[good])
        done+=sum(good)
        retries+=sum(~good)
        assert retries<1000000
    order=np.vstack(samples)
    inverse=np.empty_like(order)
    slot=np.repeat(np.arange(len(pages)),sizes)
    inverse[np.arange(N)[:,None],order]=slot
    ids={}
    kinds=np.array([ids.setdefault(w,len(ids)) for u in units for w in u])
    slots=np.repeat(inverse,lengths,axis=1)
    result={}
    for j,p in enumerate(pages):
        r,q=np.where(slots==j)
        cnt=np.bincount(r*len(ids)+kinds[q],minlength=N*len(ids)).reshape(N,-1)
        total=cnt.sum(axis=1)
        prob=np.zeros_like(cnt,dtype=float)
        for k in np.unique(total):
            ix=total==k
            probs=np.array([1-comb(int(k)-c,size)/comb(int(k),size) for c in range(cnt[ix].max()+1)])
            prob[ix]=probs[cnt[ix]]
        result[p]=prob
    return result,retries


def rows(size):
    meta,words=src.src.sample()
    lines=defaultdict(list)
    for r in grid.read_voynich():
        if r["page"] in meta and r["unit"]=="P" and not r["sequence"]:
            ws=[w for w in grid.words_of(r["body"],False) if w.isalpha()]
            if ws:
                lines[r["page"]].append(ws)
    sets=defaultdict(list)
    for key,g,p,ws in src.sample():
        sets[meta[p[0]][:-1]].append(p)
    rng=np.random.default_rng(480)
    target={}
    for method in ("Book","Words","Lines","Pages"):
        out=[]
        retries=0
        for key,ps in sorted(sets.items()):
            group=sorted(p for p in meta if meta[p][:-1]==key)
            v,failed=exchange(rng,group,lines,method,size)
            if method=="Lines":
                yield [size,method," ".join(key),"Group",len(group),failed]+["-"]*7
                if failed>100:
                    print(size,key,failed)
            retries+=failed
            for a,b,c,d in ps:
                out.append((meta[c][-1]-meta[b][-1]==1,(v[b]*v[c]).sum(axis=1),(v[a]*v[d]).sum(axis=1)))
        for name in ("All","Facing","Apart"):
            keep=[(i,o) for face,i,o in out if name in ("All","Facing" if face else "Apart")]
            inside,outside=np.mean(keep,axis=0)
            if method=="Book":
                inside,outside=inside[:1],outside[:1]
                target[name]=(inside[0]-outside[0],(inside[0]+outside[0])/2)
            diff=inside-outside
            share=(inside+outside)/2
            high=diff>=target[name][0]-1e-9
            low=share<=target[name][1]+1e-9
            if method=="Book":
                continue
            if size==50 and method=="Lines":
                assert retries==88103
            for metric,values,v in [("Inside lead",diff,target[name][0]),("Shared",share,target[name][1])]:
                low,mid,high=np.quantile(values,[.025,.5,.975])
                yield [size,method,name,metric,len(keep),retries,v,low,mid,high,len(values),
                       sum(values<=v+1e-9),sum(values>=v-1e-9)]


def main():
    with (grid.ROOT/"meaning/pages-limits.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("size moved scope score n repeats real low middle high tries below above".split())
        count=0
        for size in (50,35):
            for row in rows(size):
                vals=[round(float(v),6) if isinstance(v,float) else v for v in row]
                w.writerow(vals)
                count+=1
                if row[2]=="All":
                    print(*vals)
        print(count)


if __name__=="__main__":
    main()
