"""How often can eleven pages of nonsense match another eleven?

    python tools/room-self.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

away=importlib.import_module("room-away")
option=away.option
names=["Spread","Strip","Gap","Last","Next"]


def draws(data,name,seed=373):
    sheet={p:s for p,s,*_ in data}
    rng=np.random.default_rng(seed)
    spare=np.random.default_rng(seed+1)
    sets=option.borrow.supply(name)
    result=[]
    for p,s,starts,aim,joins,t in data:
        pairs=away.donors(p,"Other sheets",sets,sheet)
        made=np.array(option.draw(rng,spare,pairs,starts,aim,"Fits","Short",joins))[:5]
        result.append(np.column_stack((t,made)))
    return np.array(result)


def compare(values):
    n=values.shape[-1]
    assert values.shape==(11,5,501)
    tests=np.zeros((n,n),dtype=int)
    sums=np.zeros((5,n),dtype=int)
    off=~np.eye(n,dtype=bool)
    for page in values:
        close=np.abs(page[:,:,None]-page[:,None,:])<=away.tol[:,None,None]
        tests+=np.all(close,axis=0)&off
        sums+=np.sum((close&off[None])[:,:,1:],axis=2)
    group=away.near.combine(values)
    good=(np.abs(group[:,:,None]-group[:,None,:])<=away.tol[:,None,None])&off[None]
    full=np.all(good,axis=0)
    yield "Group","Five",full[:,1:].sum(axis=1)
    yield "Group","Five with no page",(full&(tests==0))[:,1:].sum(axis=1)
    yield "Pages","Five",tests[:,1:].sum(axis=1)
    for i,label in enumerate(names):
        yield "Pages",label,sums[i]
        yield "Group",label,good[i,:,1:].sum(axis=1)
        yield "Variation",label,np.std(values[:,i,:],axis=0,ddof=1)


def main():
    data=away.sample()
    rows=[]
    for name in ("Agreed","All"):
        x=draws(data,name)
        for level,stat,raw in compare(x):
            if level=="Variation":
                score=raw
                total="-"
            else:
                total=500 if level=="Group" else 5500
                score=raw/np.r_[500,np.repeat(499,500)]/(11 if level=="Pages" else 1)
            real=score[0]
            sims=score[1:]
            a,b,c=np.quantile(sims,[.025,.5,.975])
            out=[name,level,stat,raw[0],total,real,a,b,c,sum(sims<=real),sum(sims>=real)]
            rows.append([round(float(v),6) if isinstance(v,float) else v for v in out])
            if name=="Agreed" or stat=="Five":
                print(*rows[-1])
            if stat=="Five":
                assert raw[0]=={("Agreed","Group"):265,("Agreed","Pages"):23,
                               ("All","Group"):35,("All","Pages"):26}[name,level]
    with (grid.ROOT/"meaning/room-self.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool level test observed total value low median high below above".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
