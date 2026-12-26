"""What can choosing small gaps do on its own?

    python tools/room-gap-sort.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("room-gap-before")
N=5000


def clear():
    rows={}
    for start,source in [(0,src),(2,src.twins)]:
        for j,i,k,x,y,t,l,r,u in source.observations():
            if k=="First" and not u:
                side,m=t[2:4]
                rows.setdefault(m,{})[start+side]=r-l
    data=np.array([[d[j] for j in range(4)] for d in rows.values() if len(d)==4])
    assert data.shape==(27,4)
    return data


def metrics(a):
    large,small=a[:,:,:2],a[:,:,2:]
    diff=large-small
    axes=(1,2)
    return {"Difference":diff.mean(axis=axes),
            "Neighbors":((diff>0)+.5*(diff==0)).mean(axis=axes),
            "Both":(large.min(axis=2)>small.max(axis=2)).mean(axis=1),
            "Ordinary spread":large.std(axis=axes),
            "Doubtful spread":small.std(axis=axes)}


def draw(data,rng,noise):
    center=np.log(data).mean()
    spread=np.log(data).std()
    need=N*len(data)
    chunks=[]
    while need>0:
        gaps=rng.lognormal(center,spread,(65536,4))
        if noise is not None:
            small=gaps+rng.normal(0,noise,gaps.shape)<np.exp(center)
            take=small.sum(axis=1)==2
            gaps=np.take_along_axis(gaps[take],small[take].argsort(axis=1,kind="stable"),axis=1)
        chunks.append(gaps[:need])
        need-=len(chunks[-1])
    return np.rint(np.vstack(chunks)).reshape(N,len(data),4)


def main():
    data=clear()
    rng=np.random.default_rng(468)
    obs=metrics(data[None,:,:])
    with (grid.ROOT/"meaning/room-gap-sort.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("noise score real low middle high tries below above".split())
        for noise in (None,0,3,6):
            for key,values in metrics(draw(data,rng,noise)).items():
                v=obs[key][0]
                row=["Unsorted" if noise is None else str(noise),key,round(v,5),
                     *np.round(np.quantile(values,[.025,.5,.975]),5),N,sum(values<=v+1e-10),
                     sum(values>=v-1e-10)]
                w.writerow(row)
                print(*row)


if __name__=="__main__":
    main()
