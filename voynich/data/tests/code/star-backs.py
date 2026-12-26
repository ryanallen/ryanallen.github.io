"""Can meaningless sampling carry the writing habits from front to back?

    python tools/star-backs.py sources/corpora
"""
import csv
import grid
import importlib
import itertools
import numpy as np

src=importlib.import_module("star-chunks")
N=5000
patterns=np.array(list(itertools.product([0,1],repeat=3)))


def hits(data,target):
    direction=np.array([-1,-1,1])
    def gap(x):
        return (x[...,0,:]-x[...,1:,:].mean(axis=-2))*direction
    threshold=gap(target)
    assert (threshold>0).all()
    return ((gap(data)>=threshold-1e-10).all(axis=1)).sum()


def make(src_counts,targets,rng):
    return np.stack([rng.multinomial(n,c/c.sum(),size=N)@patterns/n
                     for c,n in zip(src_counts,targets)],axis=1)


def rows():
    names,pages=src.src.leaves()
    counts=np.array([[sum(src.indicators(w)[1:]==list(p) for w in words)
                       for p in patterns] for words in pages]).reshape(len(names),2,-1)
    sizes=counts.sum(axis=2)
    assert list(sizes.ravel())==list(map(len,pages))
    rates=counts@patterns/sizes[:,:,None]
    rng=np.random.default_rng(473)
    for n in (7,6):
        front=rates[-n:,0]
        back=rates[-n:,1]
        errors=abs(front[:,None,:]-back[None,:,:]).mean(axis=2)
        ref=errors.diagonal().mean()
        for j,k in enumerate(names[-n:]):
            yield [n,k,"Leaf",*abs(front[j]-back[j]),errors[j,j]]+["-"]*5
        err=np.array([errors[np.arange(n),perm].mean() for perm in itertools.permutations(range(n))])
        yield [n,"Both","Order",*abs(front-back).mean(axis=0),ref,np.median(err),
               len(err),sum(err<=ref+1e-10),"-","-"]
        for j,side in enumerate(("Back","Front")):
            actual=rates[-n:,1-j]
            samples=counts[-n:,j]
            target=sizes[-n:,1-j]
            for what,pool in [("Same",samples),("Others",samples.sum(axis=0)-samples)]:
                fake=make(pool,target,rng)
                diff=abs(fake-actual)
                values=diff.mean(axis=(1,2))
                yield [n,side,what,*diff.mean(axis=(0,1)),ref,np.median(values),
                       N,sum(values<=ref+1e-10),hits(fake,actual) if n==7 else "-",
                       hits((fake+rates[None,-n:,j])/2,rates.mean(axis=1)) if n==7 else "-"]


def main():
    with (grid.ROOT/"meaning/star-backs.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("leaves side test dy ed al actual middle tries close target both".split())
        for row in rows():
            values=[round(float(v),6) if isinstance(v,float) else v for v in row]
            w.writerow(values)
            if row[2]!="Leaf":
                print(*values)


if __name__=="__main__":
    main()
