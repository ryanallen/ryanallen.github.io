"""How often does a random subset of the same size shrink the difference?

    python tools/room-pick.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

copies=importlib.import_module("room-copies")
N=20000


def draw(x,take,rng):
    assert len(x)>=take
    if take==0:
        return np.zeros((N,2))
    idx=np.argsort(rng.random((N,len(x))),axis=1)[:,:take]
    return x[idx].sum(axis=1)


def data(match):
    pages=defaultdict(list)
    source=list(copies.sample())
    coords=copies.back.last.eleven.ink.b.boxes({p for p,*_ in source})
    for p,l,_,flags,values in source:
        j=max(n for loc,n in coords[p] if loc==l)
        have=all((l,j-i) in coords[p] for i in range(3))
        pages[p].append((values[3]-values[2],values[1]-values[0],int(flags["Both ways"]),int(have and match)))
    return {p:np.array(v) for p,v in sorted(pages.items())}


def main():
    sheet={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    rows=[]
    for match in [False,True]:
        rng=np.random.default_rng(372)
        results=defaultdict(list)
        pages=data(match)
        assert len(pages)==11
        for p,x in pages.items():
            same=x[:,2]==1
            assert same.any()
            n=int(same.sum())
            part=np.zeros((N,2))
            for b in (0,1):
                members=x[:,3]==b
                part+=draw(x[members,:2],int(sum(same&members)),rng)
            for k in ("Together",sheet[p],p):
                results[k].append((len(x),n,x[:,:2].mean(axis=0),x[same,:2].mean(axis=0),part/n))
        for k,group in results.items():
            n,m,a,b,f=zip(*group)
            before=np.mean(a,axis=0)
            after=np.mean(b,axis=0)
            fake=np.mean(f,axis=0)
            for i,name in enumerate(("Space","Width")):
                sims=fake[:,i]
                row=[k,"Page and boxes" if match else "Page",name,len(group),sum(n),sum(m),before[i],after[i],
                     *np.quantile(sims,[.025,.5,.975]),N,int(sum(sims>=after[i]-1e-10)),
                     int(sum(np.abs(sims)<=abs(after[i])+1e-10))]
                rows.append([round(float(v),5) if isinstance(v,float) else v for v in row])
                if k=="Together" or (not match and k in set(sheet.values()) and i==0):
                    print(*rows[-1])
    with (grid.ROOT/"meaning/room-pick.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page match kind pages lines keep all agreed low middle high n up close".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
