"""Compare difficulty of the two target sides for each count.

    python tools/star-direction.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("star-backs")
N=src.N
features=src.src.features
direction=np.array([-1,-1,1])


def contrast(data,scope):
    if scope=="Alone":
        return data[...,0,:]
    return data[...,0,:]-data[...,1:,:].mean(axis=-2)


def matches(fake,real,scope):
    target=contrast(real,scope)
    ok=(contrast(fake,scope)-target)*direction>=-1e-10
    masks=[(0,),(1,),(2,),(0,1),(0,2),(1,2),(0,1,2)]
    return [*target,N,*[sum(ok[:,ix].all(axis=1)) for ix in masks]]


def rows():
    names,pages=src.src.src.leaves()
    counts=np.array([[sum(src.src.indicators(w)[1:]==list(p) for w in words)
                       for p in src.patterns] for words in pages]).reshape(len(names),2,-1)
    sizes=counts.sum(axis=2)
    real=counts@src.patterns/sizes[:,:,None]
    rng=np.random.default_rng(473)
    for j,target in enumerate(("Back","Front")):
        side=counts[:,j]
        for label,pool in [("Same",side),("Others",side.sum(axis=0)-side)]:
            fake=src.make(pool,sizes[:,1-j],rng)
            for scope in ("Relative","Alone"):
                values=matches(fake,real[:,1-j],scope)
                if label=="Same" and scope=="Relative":
                    assert values[-1]==[2187,1][j]
                yield [label,target,scope,*values]
    pair=[]
    for j,target in enumerate(("Front","Back")):
        fake=src.make(counts.sum(axis=1),sizes[:,j],rng)
        pair.append(fake)
        for scope in ("Relative","Alone"):
            yield ["Pooled",target,scope,*matches(fake,real[:,j],scope)]
    for scope in ("Relative","Alone"):
        difference=contrast(real[:,0],scope)-contrast(real[:,1],scope)
        made=contrast(pair[0],scope)-contrast(pair[1],scope)
        bigger=(np.abs(made)>=abs(difference)-1e-10).sum(axis=0)
        yield ["Difference","Both",scope,*difference,N,*bigger,*["-"]*4]


def main():
    with (grid.ROOT/"meaning/star-direction.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool target scope dy ed al tries y e a ye ya ea all".split())
        for row in rows():
            values=[round(float(v),6) if isinstance(v,float) else v for v in row]
            w.writerow(values)
            print(*values)


if __name__=="__main__":
    main()
