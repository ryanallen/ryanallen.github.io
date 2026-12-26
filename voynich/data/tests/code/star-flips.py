"""Check both directions on the six complete later leaves.

    python tools/star-flips.py sources/corpora
"""
import csv
import grid
import importlib
import itertools
import numpy as np

src=importlib.import_module("star-backs")
N=5000


def rows():
    nums,pages=src.src.src.leaves()
    assert nums.pop(0)==58
    counts=np.array([[sum(src.src.indicators(w)[1:]==list(p) for w in words)
                       for p in src.patterns] for words in pages[2:]]).reshape(len(nums),2,-1)
    sizes=counts.sum(axis=2)
    rates=counts@src.patterns/sizes[:,:,None]
    diff=rates[:,0]-rates[:,1]
    rng=np.random.default_rng(475)
    pool=counts.sum(axis=1)
    fake=src.make(pool,sizes[:,0],rng)-src.make(pool,sizes[:,1],rng)
    for j,n in enumerate(nums):
        for f,v in zip(src.src.features,diff[j]):
            yield ["Single",n,f,v]+["-"]*6
    for omit in [None]+nums:
        keep=[j for j,n in enumerate(nums) if n!=omit]
        obs=diff[keep].mean(axis=0)
        signs=np.array(list(itertools.product([-1,1],repeat=len(keep))))
        flipped=(signs@diff[keep])/len(keep)
        random=fake[:,keep].mean(axis=1)
        for j,key in enumerate(src.src.features+["Biggest"]):
            def score(a):
                return abs(a).max(axis=-1) if j==3 else a[...,j]
            v=score(obs)
            result=["All" if omit is None else "Omit",omit or "-",key,v,len(signs),
                    sum(abs(score(flipped))>=abs(v)-1e-10),N,
                    sum(abs(score(random))>=abs(v)-1e-10),
                    *np.quantile(score(random),[.025,.975])]
            yield result


def main():
    with (grid.ROOT/"meaning/star-flips.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("test leaf feature difference flips far tries hits low high".split())
        for row in rows():
            values=[round(float(v),6) if isinstance(v,float) else v for v in row]
            w.writerow(values)
            if row[0]=="All" or row[2]=="ed" or row[2]=="Biggest":
                print(*values)


if __name__=="__main__":
    main()
