"""Offer a single extra width and check both sides of the line break.

    python tools/room-spare.py sources/corpora
"""
import csv
from collections import defaultdict
import grid
import importlib
import numpy as np

near=importlib.import_module("room-nearer")
N=near.N


def lines(rng,optional,rule,widths,spaces,starts,target,take):
    pending=rng.choice(widths,N)
    pool=widths[widths<=np.median(widths)] if rule=="Short" else widths
    draw=[]
    firsts=[]
    extras=[]
    for j,start in enumerate(starts):
        alt=optional.choice(pool,N)
        aim=target+rng.uniform(-.5,.5,N)
        used=start+pending
        assert np.all(used<aim)
        ink=pending.copy()
        first=pending.copy()
        last=pending.copy()
        gap=np.zeros(N)
        active=np.ones(N,dtype=bool)
        spare=np.zeros(N,dtype=bool)
        while np.any(active):
            ix=np.flatnonzero(active)
            trial=rng.choice(widths,len(ix))
            space=rng.choice(spaces,len(ix))
            short=aim[ix]-used[ix]
            end=trial+space-short
            use=(end<short)
            swap=(end>0)&(np.abs(alt[ix]+space-short)<np.minimum(short,end))&(rule!="None")
            keep=ix[~use|swap]
            pending[keep]=trial[~use|swap]
            spare[ix[swap]]=True
            active[ix[end>0]]=False
            write=use|swap
            ids=ix[write]
            new=np.where(swap,alt[ix],trial)[write]
            last[ids]=new
            gap[ids]=space[write]
            ink[ids]+=new
            used[ids]+=new+space[write]
            after=ix[(end>0)&use&~swap]
            pending[after]=rng.choice(widths,len(after))
        extra=used-aim
        change=np.minimum(np.maximum(extra,0),gap)
        used-=change
        gap-=change
        if j in take:
            firsts.append(first*(1+np.clip((aim-used)/ink,-.02,.02)))
        extras.append(spare)
        draw.append([used,aim,ink,last,gap,(extra>0).astype(float)])
    return np.array(draw).transpose(1,0,2),np.mean(firsts,axis=0),np.mean(extras,axis=0)


def main():
    rows=[]
    base=list(near.samples())
    boxes=near.sizes.ink.b.boxes({p for p,group,truth,inputs in base})
    for rule in ["None","Any","Short"]:
        rng=np.random.default_rng(356)
        extra=np.random.default_rng(357)
        data=defaultdict(list)
        for page,group,truth,inputs in base:
            d=boxes[page]
            ends,unit=near.sizes.ink.rows(page,d)
            take={}
            for j,(l,x,y) in enumerate(ends):
                if j and (l,1) in d and int(l.split(".")[1])==int(ends[j-1][0].split(".")[1])+1:
                    word,a,b,_=d[l,1]
                    take[j]=(b-a)/unit
            assert take
            if rule=="None":
                state=rng.bit_generator.state
                traditional=near.lines(rng,*inputs,.5,True)
                rng.bit_generator.state=state
            draw,first,used=lines(rng,extra,rule,*inputs,take)
            if rule=="None":
                assert np.allclose(traditional,draw)
            result=near.scores(draw,2)[:4]
            data[group].append(([*truth,np.mean(list(take.values()))],[*result,first,used],len(take)))
        for group,values in data.items():
            actual,made,nums=zip(*values)
            target=near.combine(actual)
            trial=near.combine(made)
            good=np.abs(trial[:5]-target[:,None])<=np.array([.1,1,.1,.25,.25])[:,None]
            row=[rule,group,len(values),sum(nums),*target,*np.median(trial,axis=1),*good.sum(axis=1)]
            row.extend(np.all(good[:k],axis=0).sum() for k in [3,4,5])
            rows.append([round(float(x),5) if isinstance(x,float) else x for x in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/room-spare.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("choice group pages joins spread strip gap last first made count space end start used a b c d e three four five".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
