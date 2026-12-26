"""Compare exact paragraph sizes filled with independent invented or borrowed words.

    python tools/pages-fill.py sources/corpora
"""
import csv
import grid
import importlib
from math import comb
import numpy as np
from scipy.sparse import csr_matrix

paras=importlib.import_module("pages-paras")
N=500
K=35


def profile(words,width):
    n=len(words[0])
    assert n>=K
    data=csr_matrix((np.ones(words.size,dtype=np.int32),words.ravel(),
                     np.arange(len(words)+1)*n),shape=(len(words),width))
    data.sum_duplicates()
    prob=np.array([1-comb(n-i,K)/comb(n,K) for i in range(n+1)])
    return csr_matrix((prob[data.data],data.indices,data.indptr),shape=data.shape)


def scores(pages,width):
    a,b,c,d=[profile(x,width) for x in pages]
    i=np.asarray(b.multiply(c).sum(axis=1)).ravel()
    o=np.asarray(a.multiply(d).sum(axis=1)).ravel()
    repeats=K-np.mean([np.asarray(x.sum(axis=1)).ravel() for x in (a,b,c,d)],axis=0)
    return np.column_stack(((i+o)/2,i-o,repeats))


def draw(rule,lengths,donors,rng):
    if type(rule)==int:
        p=1/np.arange(1,rule+1)
        pieces=rng.choice(rule,(2,N,sum(lengths)),p=p/p.sum())
        return pieces[0]*rule+pieces[1]
    pool=np.concatenate(donors)
    if rule=="Pool":
        return rng.choice(pool,(N,sum(lengths)))
    assert rule=="Paragraph"
    edges=np.cumsum([0]+list(map(len,donors)))
    out=[]
    for n in lengths:
        sources=rng.integers(len(donors),size=(N,1))
        out.append(pool[rng.integers(edges[sources],edges[sources+1],size=(N,n))])
    return np.hstack(out)


def rows():
    meta,words=paras.faces.src.sample()
    sizes={p:list(map(len,ps)) for _,pages,_,all_ps in paras.book() for p,ps in zip(pages,all_ps)}
    ids={}
    tokens={p:np.array([ids.setdefault(w,len(ids)) for w in ws]) for p,ws in words.items()}
    rng=np.random.default_rng(497)
    groups=[]
    for sheet,group,pages,ws in paras.faces.sample():
        donors=[tokens[p] for p in sorted(meta) if meta[p][:3]==meta[pages[0]][:3]
                and p[:-1] not in {q[:-1] for q in pages}]
        if not donors:
            yield [sheet,"Omitted",0,0]+["-"]*10
            continue
        assert all(sum(sizes[p])==len(words[p]) for p in pages)
        groups.append((sheet,group,pages,donors))
    assert len(groups)==26
    results={}
    for rule in ("Book",16,32,64,"Pool","Paragraph"):
        measures=[]
        for sheet,group,pages,donors in groups:
            if rule=="Book":
                x=[tokens[p][None,:] for p in pages]
            else:
                x=[draw(rule,sizes[p],donors,rng) for p in pages]
            measures.append(scores(x,rule**2 if type(rule)==int else len(ids)))
        for group in ("All","H","B","S"):
            vals=[m for (_,g,_,_),m in zip(groups,measures) if group in ("All",g)]
            v=np.mean(vals,axis=0)
            if rule=="Book":
                results[group]=v[0]
            row=[group,rule,len(vals),len(v)]
            for vec in v.T:
                row.extend([vec.mean(),*np.quantile(vec,[.025,.975])])
            obs=results[group]
            joint=np.sum(np.all(v>=(obs-1e-10),axis=1))
            yield row+[joint]


def main():
    same=np.arange(K)[None,:]
    one=0*same
    assert np.allclose(scores([same]*4,K),[[K,0,0]])
    assert np.allclose(scores([one]*4,K),[[1,0,K-1]])
    assert np.allclose(scores([one,same,same,one+1],K),[[K/2,K,(K-1)/2]])
    with (grid.ROOT/"meaning/pages-fill.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("set rule sheets runs shared low high lead left right repeats few many allthree".split())
        for r in rows():
            vals=[round(float(v),5) if isinstance(v,float) else v for v in r]
            w.writerow(vals)
            if r[0]=="All" or not r[2]:
                print(*vals,flush=True)


if __name__=="__main__":
    main()
