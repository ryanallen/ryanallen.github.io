"""Keep paragraphs intact or let a nonsense paragraph repeat its own words.

    python tools/star-paragraphs.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("star-backs")
N=5000


def features(ps):
    return np.array([[sum(src.src.indicators(w)[1:]==list(p) for line in para for w in line)
                      for p in src.patterns] for para in ps])


def score(p,n):
    def rate(side):
        c=side.sum(axis=-2)
        return c@src.patterns/c.sum(axis=-1,keepdims=True)
    dist=abs(rate(p[...,:n,:])-rate(p[...,n:,:]))
    return np.concatenate((dist,dist.mean(axis=-1,keepdims=True)),axis=-1)


def test(rng,a,b):
    n=len(a)
    ps=a+b
    p=features(ps)
    ref=score(p,n)
    leave=np.array([score(np.delete(p,j,axis=0),n-int(j<n)) for j in range(len(p))])
    idx=rng.permuted(np.tile(np.arange(len(p)),(N,1)),axis=1)
    flip=score(p[idx],n)
    base=p.sum(axis=0)/p.sum()
    def repeat(length):
        choices=rng.multinomial(length,base,N)
        return rng.multinomial(length,choices/length)
    fake=score(np.stack([repeat(k) for k in p.sum(axis=1)],axis=1),n)
    return ref,leave,flip,fake


def rows():
    data=list(src.src.groups())[2:]
    rng=np.random.default_rng(476)
    tests=[]
    for (name,a),(back,b) in zip(data[::2],data[1::2]):
        assert name[:-1]==back[:-1]
        ref,leave,flip,fake=test(rng,a,b)
        names=[f"{side}.{j+1}" for side,ps in ((name,a),(back,b)) for j in range(len(ps))]
        tests.append((ref,flip,fake))
        for j,feature in enumerate(src.src.features+["Average"]):
            k=leave[:,j].argmin()
            yield [name[:-1],feature,len(a),len(b),ref[j],names[k],leave[k,j],N,
                   sum(flip[:,j]>=ref[j]-1e-9),sum(fake[:,j]>=ref[j]-1e-9)]
    ref,flip,fake=[np.max(g,axis=0) for g in zip(*tests)]
    for j,feature in enumerate(src.src.features+["Average"]):
        yield ["Biggest",feature,"-","-",ref[j],"-","-",N,
               sum(flip[:,j]>=ref[j]-1e-9),sum(fake[:,j]>=ref[j]-1e-9)]


def main():
    with (grid.ROOT/"meaning/star-paragraphs.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("leaf feature front back gap omit after tries trade fake".split())
        for row in rows():
            values=[round(float(v),6) if isinstance(v,float) else v for v in row]
            w.writerow(values)
            if row[0] in ("f108","f111","Biggest") or row[1]=="Average":
                print(*values)


if __name__=="__main__":
    main()
