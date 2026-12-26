"""Compare the current opening with the other possible backs and fronts.

    python tools/star-opening.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("star-rank")
N=5000
flags=np.array([[a,b,c] for a in (0,1) for b in (0,1) for c in (0,1)])


def samples(bits,n,rng,method):
    hist=np.array([np.all(bits==mask,axis=1).sum() for mask in flags])
    assert hist.sum()==len(bits)
    if method=="Draw":
        scores=rng.multinomial(n,hist/hist.sum(),N)
    else:
        scores=rng.multivariate_hypergeometric(hist,n,size=N)
    return scores@flags


def compare(data,n,rng):
    first=[]
    last=[]
    for leaf,(turn,paras) in data.items():
        for which,group in [(first,paras[:turn]),(last,paras[turn:])]:
            which.append(np.asarray([w for p in group for line in p for w in line]))
    assert list(data)==["f103","f104","f107","f108","f111","f112"]
    i,j=3,4
    assert min(map(len,first+last))>=n
    front=np.array([a[:n].sum(axis=0) for a in first])
    back=np.array([a[-n:].sum(axis=0) for a in last])
    dist=abs(back[:,None,:]-front[None,:,:]).sum(axis=2)
    mask=~np.eye(6,dtype=bool)
    turns=abs(np.array([a[-n:].sum(axis=0) for a in first])-
              np.array([a[:n].sum(axis=0) for a in last])).sum(axis=1)
    goal=dist[i,j]
    best=dist[mask].min()
    for method in ("Draw","Mix"):
        x=np.stack([samples(a,n,rng,method) for a in first],axis=1)
        y=np.stack([samples(a,n,rng,method) for a in last],axis=1)
        d=abs(y[:,:,None,:]-x[:,None,:,:]).sum(axis=3)
        smallest=d[:,mask].min(axis=1)
        yield [n,method,*back[i],*front[j],goal,sum(dist[mask]<=goal),sum(turns<=goal),
               best,N,sum(d[:,i,j]<=goal),sum(smallest<=goal),sum(smallest<=best)]


def main():
    rng=np.random.default_rng(491)
    with (grid.ROOT/"meaning/star-opening.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy n method dy1 ed1 al1 dy2 ed2 al2 gap close turns best tries there any small".split())
        for name,data in src.copies():
            for n in (50,25,100):
                for row in compare(data,n,rng):
                    if n==50 or name=="ZL":
                        print(name,*row)
                    w.writerow([name]+row)


if __name__=="__main__":
    main()
