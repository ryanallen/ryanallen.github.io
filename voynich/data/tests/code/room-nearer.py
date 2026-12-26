"""Pick the nearer end of the line, then try small adjustments.

    python tools/room-nearer.py sources/corpora
"""
import csv
from collections import defaultdict
import grid
import importlib
import numpy as np

pile=importlib.import_module("room-pile")
share=pile.share
sizes=share.sizes
N=500


def lines(rng,widths,spaces,starts,target,wobble,squeeze):
    pending=rng.choice(widths,N)
    rows=[]
    for start in starts:
        aim=target+rng.uniform(-wobble,wobble,N)
        used=start+pending
        assert np.all(used<aim)
        ink=pending.copy()
        last=pending.copy()
        gap=np.zeros(N)
        active=np.ones(N,dtype=bool)
        while np.any(active):
            ix=np.flatnonzero(active)
            candidate=rng.choice(widths,len(ix))
            space=rng.choice(spaces,len(ix))
            end=used[ix]+space+candidate
            under=end<=aim[ix]
            take=under | (end-aim[ix]<aim[ix]-used[ix])
            use=ix[take]
            last[use]=candidate[take]
            ink[use]+=candidate[take]
            gap[use]=space[take]
            used[use]=end[take]
            active[ix[~under]]=False
            pending[ix[~take]]=candidate[~take]
            after=ix[take & ~under]
            pending[after]=rng.choice(widths,len(after))
        extra=used-aim
        if squeeze:
            change=np.minimum(np.maximum(extra,0),gap)
            used-=change
            gap-=change
        assert np.all(gap>=0)
        rows.append([used,aim,ink,last,gap,(extra>0).astype(float)])
    return np.array(rows).transpose(1,0,2)


def scores(draw,pct):
    used,aim,ink,last,gaps,over=draw
    frac=(aim-used)/ink
    if pct!="Force":
        frac=np.clip(frac,-pct/100,pct/100)
    end=used+ink*frac
    if pct=="Force":
        assert np.allclose(end,aim)
    return np.std(end,axis=0,ddof=1),pile.most(end,1/3),gaps.mean(axis=0),(last*(1+frac)).mean(axis=0),over.mean(axis=0)


def samples():
    groups={s:r["set"] for r in grid.read_tsv(grid.ROOT/"meaning/room-share.tsv") for s in r["sheets"].split()}
    sheet={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    keys={r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/room-sizes.tsv") if r["selected"]=="Yes"}
    coords=sizes.ink.b.boxes(keys)
    for page,selected,unit,bad,starts,words,gaps,ends in sizes.sample():
        if not selected:
            continue
        middle=np.median([x for x in starts if x is not None])
        starts=np.array([middle if x is None else x for x in starts])/unit
        target=np.median(ends)/unit
        d=coords[page]
        widths=[]
        for line,x,y in sizes.ink.rows(page,d)[0]:
            row={j:b for (k,j),b in d.items() if k==line}
            last=row[max(row)]
            assert last[2]==x
            widths.append((x-last[1])/unit)
        final=share.measured(page,coords,unit)[0]
        actual=np.std(ends,ddof=1)/unit,pile.most(np.array(ends)[:,None]/unit,1/3)[0],final,np.mean(widths)
        inputs=np.array(words)/unit,np.array([g for g in gaps if g>=0])/unit,starts,target
        yield page,groups[sheet[page]],actual,inputs


def combine(values):
    a=np.array(values)
    return np.array([np.median(a[:,i],axis=0) if i<2 else np.mean(a[:,i],axis=0) for i in range(a.shape[1])])


def main():
    data=list(samples())
    tol=np.array([.1,1,.1,.25])
    limits=list(range(13))+["Force"]
    rows=[]
    for wobble in [0,.5,1]:
        for squeeze in [False,True]:
            rng=np.random.default_rng(356)
            pages=defaultdict(list)
            for page,group,actual,inputs in data:
                draw=lines(rng,*inputs,wobble,squeeze)
                pages[group].append((actual,draw))
            for group in ["Choose","Check"]:
                actual,draws=zip(*pages[group])
                target=combine(actual)
                trials={}
                for limit in limits:
                    if group=="Check" and limit not in (0,pick,"Force"):
                        continue
                    made=combine([scores(draw,limit) for draw in draws])
                    hits=np.abs(made[:4]-target[:,None])<=tol[:,None]
                    trials[limit]=[*np.median(made,axis=1),*hits.sum(axis=1),
                                   np.all(hits[:3],axis=0).sum(),np.all(hits,axis=0).sum()]
                if group=="Choose":
                    pick=min(limits[:-1],key=lambda k:abs(trials[k][0]-target[0]))
                for limit,result in trials.items():
                    row=[group,wobble,"Yes" if squeeze else "No",limit,"Yes" if limit==pick else "No",
                         *target,*result]
                    rows.append([round(float(x),5) if isinstance(x,float) else x for x in row])
                    if group=="Check" and limit==pick:
                        print(*rows[-1])
    with (grid.ROOT/"meaning/room-nearer.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group wobble squeeze limit chosen spread together gap word made cluster space width over a b c d three all".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
