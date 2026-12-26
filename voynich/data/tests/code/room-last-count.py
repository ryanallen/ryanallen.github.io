"""Compare the number of signs at line ends with ordinary wrapping.

    python tools/room-last-count.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
import random
from statistics import median

src=importlib.import_module("room-washington")
N=1000


def high(ends):
    x=sorted(ends)
    n=9*(len(x)-1)
    i,j=divmod(n,10)
    return x[i] if not j else (x[i]*(10-j)+x[i+1]*j)/10


def pages():
    for p,rows in src.voynich():
        if not rows:
            continue
        margin=high([g[-1][2] for g in rows])
        gap=median([max(0,b[1]-a[2]) for row in rows for a,b in zip(row,row[1:])])
        source=[(row[0][1],row[-1][2],[(len(grid.eva_signs(w)),b-a) for w,a,b in row]) for row in rows]
        assert all(item[0]>0 and item[1]>0 for a,b,line in source for item in line)
        yield source,margin,gap


def draw(source,margin,gap,rule,inside,rng):
    pool=[v for a,b,row in source for v in (row[1:-1] if inside else row)]
    overflow=0
    carry=None
    rows=[]
    for start,finish,row in source:
        if rule=="Count":
            chosen=[rng.choice(pool) for _ in row]
            end=start+sum(w for n,w in chosen)+gap*(len(chosen)-1)
        else:
            carry=carry or rng.choice(pool)
            chosen=[carry]
            end=start+carry[1]
            overflow+=int(end>margin)
            while True:
                carry=rng.choice(pool)
                if end+gap+carry[1]>margin:
                    break
                end+=gap+carry[1]
                chosen.append(carry)
            if rule!="Wrap":
                fits=[v for v in rng.choices(pool,k=4) if end+gap+v[1]<=margin]
                if fits:
                    item=max(fits,key=lambda t:t[1]) if rule=="Wide" else min(fits,key=lambda t:t[0])
                    end+=gap+item[1]
                    chosen.append(item)
        if len(chosen)>=5:
            rows.append((start,end,chosen))
    return rows,overflow


def measure(pages):
    eligible=0
    full=0
    last=before=0
    for rows in pages:
        if not rows:
            continue
        eligible+=len(rows)
        edge=high([b for a,b,row in rows])-.05
        for a,b,row in rows:
            if b<edge:
                continue
            full+=1
            middle=sum(v[0] for v in row[1:-1])
            last+=row[-1][0]-middle/(len(row)-2)
            before+=row[-2][0]-(middle-row[-2][0])/(len(row)-3)
    return eligible,full,full/eligible,last/full,before/full


def main():
    rng=random.Random(458)
    data=list(pages())
    real=measure([r for r,m,g in data])
    print(len(data),real)
    assert real[:2]==(379,280) and abs(real[3]+.851512)<1e-5
    out=[]
    for inside in (True,False):
        for rule in ("Count","Wrap","Wide","Short"):
            values=[]
            overflow=0
            for _ in range(N):
                drawn=[draw(r,m,g,rule,inside,rng) for r,m,g in data]
                overflow+=sum(e for pageset,e in drawn)
                values.append(measure([pageset for pageset,e in drawn]))
            for name,x,v in zip(("Eligible","Full","Fraction","Last","Before"),real,np.array(values).T):
                row=["Inside" if inside else "All",rule,name,x,*np.quantile(v,[.025,.5,.975]),
                     N,sum(v<=x+1e-10),sum(v>=x-1e-10),overflow]
                out.append([round(float(z),6) if isinstance(z,float) else z for z in row])
                if name in ("Fraction","Last","Before"):
                    print(*out[-1])
    with (grid.ROOT/"meaning/room-last-count.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool rule test page low mid high tries below above overflow".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
