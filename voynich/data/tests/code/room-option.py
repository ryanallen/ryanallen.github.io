"""Try one spare word with its own space as the next word crosses the edge.

    python tools/room-option.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

borrow=importlib.import_module("room-borrow")
near=borrow.near
N=borrow.N


def draw(rng,spare,pairs,starts,target,rule,pool,joins,offset=None,ends=None,raw=None):
    widths,spaces=pairs.T
    possible=pairs if pool=="Any" else pairs[widths<=np.median(widths)]
    pending=rng.choice(widths,N)
    rows=[]
    nexts=[]
    selected=[]
    for i,x in enumerate(starts):
        first=pending.copy()
        aim=target+rng.uniform(-.5,.5,N)
        if offset is not None:
            aim+=offset[i]
        used=x+pending
        assert np.all(used<aim)
        ink=pending.copy()
        end=pending.copy()
        gap=np.zeros(N)
        active=np.ones(N,dtype=bool)
        alt,blank=possible[spare.integers(len(possible),size=N)].T
        chosen=np.zeros(N,dtype=bool)
        while active.any():
            ids=np.flatnonzero(active)
            index=rng.integers(len(widths),size=len(ids))
            rng.integers(len(widths),size=len(ids))  # Match the separate space draw.
            word=widths[index]
            space=spaces[index]
            room=aim[ids]-used[ids]
            extra=word+space-room
            other=alt[ids]+blank[ids]-room
            take=extra<room
            swap=np.zeros(len(ids),dtype=bool)
            if rule=="Closer":
                swap=(extra>0)&(abs(other)<np.minimum(extra,room))
            if rule=="Fits":
                swap=(extra>0)&(other<=0)
            active[ids[extra>0]]=False
            chosen[ids[swap]]=True
            keep=take|swap
            where=ids[keep]
            new=np.where(swap,alt[ids],word)[keep]
            newgap=np.where(swap,blank[ids],space)[keep]
            used[where]+=new+newgap
            ink[where]+=new
            end[where]=new
            gap[where]=newgap
            pending[ids[~take|swap]]=word[~take|swap]
            after=ids[(extra>0)&take&~swap]
            pending[after]=rng.choice(widths,len(after))
        change=np.minimum(np.maximum(used-aim,0),np.minimum(.125,gap))
        used-=change
        gap-=change
        if raw is not None:
            raw.append((used,aim,ink,end,gap,first))
        if ends is not None:
            ends.append(used+ink*np.clip((aim-used)/ink,-.02,.02))
        if i in joins:
            nexts.append(first*(1+np.clip((aim-used)/ink,-.02,.02)))
        selected.append(chosen)
        rows.append([used,aim,ink,end,gap,(used>aim).astype(float)])
    d=np.array(rows).transpose(1,0,2)
    return [*near.scores(d,2)[:4],np.mean(nexts,axis=0),np.mean(selected,axis=0)]


def samples():
    data=list(borrow.inputs())
    coords=near.sizes.ink.b.boxes({p for p,_,_ in data})
    for p,starts,aim in data:
        d=coords[p]
        ends,u=near.sizes.ink.rows(p,d)
        take={}
        for j,(l,x,y) in enumerate(ends):
            if j and (l,1) in d and int(l.split(".")[1])==int(ends[j-1][0].split(".")[1])+1:
                w,a,b,_=d[l,1]
                take[j]=(b-a)/u
        yield p,starts,aim,take


def main():
    data=list(samples())
    target=np.array([*borrow.target(),np.mean([np.mean(list(t.values())) for _,_,_,t in data])])
    count=sum(len(t) for _,_,_,t in data)
    assert count==57 and round(target[-1],5)==4.98737
    rows=[]
    for name in ("All","Agreed"):
        pools=borrow.supply(name)
        for rule,pool in [("None","Any"),("Closer","Any"),("Closer","Short"),("Fits","Any"),("Fits","Short")]:
            rng=np.random.default_rng(373)
            spare=np.random.default_rng(374)
            made=near.combine([draw(rng,spare,pools[p],starts,aim,rule,pool,take) for p,starts,aim,take in data])
            hits=np.abs(made[:5]-target[:,None])<=np.array([.1,1,.1,.25,.25])[:,None]
            row=[name,rule,pool,count,*target,*np.median(made,axis=1),*hits.sum(axis=1),
                 *(np.all(hits[:i],axis=0).sum() for i in (3,4,5))]
            rows.append([round(float(x),5) if isinstance(x,float) else x for x in row])
            print(*row[:3],*rows[-1][9:])
            if rule=="None":
                assert row[-3]==(199 if name=="All" else 352)
    with (grid.ROOT/"meaning/room-option.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool rule choice n spread strip gap end start fake count space last first used a b c d e three four five".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
