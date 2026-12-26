"""Compare variations after dropping the most uneven margins.

    python tools/room-trim.py sources/corpora
"""
import grid
import csv
import importlib
import itertools
import numpy as np

test=importlib.import_module("room-self")


def score(d,name,method,drop):
    stats=d.std(axis=0,ddof=1)
    group=test.away.near.combine(d)
    ok=np.abs(group[:,1:]-group[:,:1])<=test.away.tol[:,None]
    row=[name,method,drop,len(d),int(np.all(ok,axis=0).sum())]
    for v in stats:
        row.extend([round(v[0],5),round(np.median(v[1:]),5),int(sum(v[1:]>=v[0]))])
    return row


def main():
    data=test.away.sample()
    keys=[p for p,*_ in data]
    rows=[]
    for name in ("Agreed","All","Omit long"):
        x=test.draws(data,name)
        rank=np.argsort(-x[:,0,:],axis=0,kind="stable")
        for m in range(3):
            loc=rank[m:]
            arr=np.take_along_axis(x,loc[:,None,:],axis=0)
            real=sorted(rank[:m,0])
            drop=" ".join(keys[j] for j in real) or "-"
            own=score(arr,name,"Largest",drop)
            rows.append(own)
            other=[]
            for omit in itertools.combinations(range(len(data)),m):
                v=np.delete(x,omit,axis=0)
                key=" ".join(keys[j] for j in omit) or "-"
                row=score(v,name,"Same pages",key)
                if key==drop:
                    assert row[5::3]==own[5::3]
                other.append(row)
            print(*own,"range",min(r[7] for r in other),max(r[7] for r in other))
            rows.extend(other)
    with (grid.ROOT/"meaning/room-trim.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool method omit pages hits edge fake a pile cluster b gap space c last end d next start e".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
