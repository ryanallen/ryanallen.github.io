"""Compare paragraph trades with and without the short-page cutoff.

    python tools/pages-paras.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
from math import comb
import numpy as np

src=importlib.import_module("pages-both")
faces=importlib.import_module("pages-faces")
N=1000


def book():
    meta,words=faces.src.sample()
    paras=defaultdict(list)
    for r in grid.read_voynich():
        p=r["page"]
        if p in meta and r["unit"]=="P" and not r["sequence"]:
            if r["start"] or not paras[p]:
                paras[p].append([])
            paras[p][-1].extend(w for w in grid.words_of(r["body"],False) if w.isalpha())
    groups=defaultdict(list)
    for key,g,p,ws in faces.sample():
        groups[meta[p[0]][:-1]].append(p)
    for key,sheets in sorted(groups.items()):
        ps=sorted(p for p in meta if meta[p][:-1]==key)
        yield key,ps,sheets,[paras[p] for p in ps]


def trades(rng,paragraphs,style,cut):
    owned=[(j,p) for j,items in enumerate(paragraphs) for p in items]
    owners=np.array([j for j,p in owned])
    lengths=np.array([len(p) for j,p in owned])
    starts=np.where(np.diff(owners,prepend=-1)!=0)[0]
    tag=lengths//10 if style=="Lengths" else lengths*0
    batches=[]
    need=N
    failures=0
    while need:
        idx=np.tile(np.arange(len(owned)),(max(need,256),1))
        if style=="Free":
            idx=rng.permuted(idx,axis=1)
        elif style=="Lengths":
            for b in np.unique(tag):
                idx[:,tag==b]=rng.permuted(idx[:,tag==b],axis=1)
        ok=(np.add.reduceat(lengths[idx],starts,axis=1)>=cut).all(axis=1)
        if ok.sum()>=need:
            end=np.where(ok)[0][need-1]+1
            ok,idx=ok[:end],idx[:end]
        need-=ok.sum()
        failures+=sum(~ok)
        assert failures<5000000
        batches.append(idx[ok])
    orders=np.vstack(batches)
    unchanged=np.logical_and.reduceat(owners[orders]==owners,starts,axis=1).mean()
    slots=np.empty_like(orders)
    slots[np.arange(N)[:,None],orders]=owners
    ids={}
    kinds=np.array([ids.setdefault(w,len(ids)) for j,p in owned for w in p])
    owner=np.repeat(slots,lengths,axis=1)
    results=[]
    for j in range(len(paragraphs)):
        r,q=np.where(owner==j)
        results.append(np.bincount(r*len(ids)+kinds[q],minlength=N*len(ids)).reshape(N,-1))
    return results,failures,unchanged

def profile(counts,n):
    out=np.zeros_like(counts,dtype=float)
    totals=counts.sum(axis=1)
    for t in np.unique(totals):
        k=totals==t
        out[k]=np.array([1-comb(int(t)-c,n)/comb(int(t),n) for c in range(counts[k].max()+1)])[counts[k]]
    return out


def rows():
    target={}
    rng=np.random.default_rng(490)
    for style,cut in [("Book",35),("Free",35),("Lengths",35),("Free",10),("Lengths",10)]:
        values=defaultdict(list)
        total=stayed=fail=0
        for key,ps,sheets,pars in book():
            counts,failed,unchanged=trades(rng,pars,style,cut)
            if style!="Book":
                yield [style,cut,"-"," ".join(key),len(ps),failed,unchanged]+["-"]*7
            total+=len(ps)
            stayed+=len(ps)*unchanged
            fail+=failed
            for n in sorted({cut,10}):
                v={p:profile(c,n) for p,c in zip(ps,counts)}
                for a,b,c,d in sheets:
                    values[n].append(((v[b]*v[c]).sum(axis=1),(v[a]*v[d]).sum(axis=1)))
        if cut==10:
            assert not fail
        for n,pairs in values.items():
            i,o=np.mean(pairs,axis=0)
            table=np.column_stack(((i+o)/2,i-o))
            if style=="Book":
                target[n]=table[0]
                continue
            train,check=np.split(table,2)
            d=src.distance(train,target[n])
            yield [style,cut,n,"All",total,fail,stayed/total,*target[n],*train.mean(axis=0),
                   d,len(check),sum(src.distance(train,check)>=d-1e-10)]


def main():
    with (grid.ROOT/"meaning/pages-paras.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule cutoff words group pages rejected same shared diff fake lead distance tries far".split())
        count=0
        for r in rows():
            vals=[round(float(v),6) if isinstance(v,float) else v for v in r]
            w.writerow(vals)
            count+=1
            if r[3]=="All" or r[5]>1000:
                print(*vals,flush=True)
        print(count)


if __name__=="__main__":
    main()
