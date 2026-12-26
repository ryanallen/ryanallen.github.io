"""Give a nonsense writer words and spaces from other sheets.

    python tools/room-away.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

option=importlib.import_module("room-option")
last=option.borrow.last
near=option.near
tol=np.array([.1,1,.1,.25,.25])


def sample():
    sheet={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    seen,_=last.measures()
    ends,_=last.eleven.measure()
    result=[]
    for p,starts,aim,joins in option.samples():
        v=np.array([x/u for x,b,u in ends[p].values()])
        t=np.array([v.std(ddof=1),near.pile.most(v[:,None],1/3)[0],
                    *last.averages(seen[p].values(),False),np.mean(list(joins.values()))])
        result.append((p,sheet[p],starts,aim,joins,t))
    assert np.allclose(near.combine([v[-1] for v in result])[:4],option.borrow.target())
    return result


def donors(p,mode,sets,sheet):
    if mode=="Own":
        return sets[p]
    others=[k for k in sets if k!=p and (mode=="Other pages" or sheet[k]!=sheet[p])]
    assert p not in others and len(others)<len(sets)
    if mode=="Other sheets":
        assert all(sheet[k]!=sheet[p] for k in others)
    return np.concatenate([sets[k] for k in others])


def counts(p,name,mode,rule,n,t,m):
    ok=np.abs(m[:5]-t[:,None])<=tol[:,None]
    hits=np.all(ok,axis=0)
    return [p,name,mode,rule,n,*t,*np.median(m,axis=1),*ok.sum(axis=1),
            *[np.all(ok[:i],axis=0).sum() for i in (3,4,5)]],hits


def run(data,sets,name,mode,rule,seed=373):
    sheet={p:s for p,s,*_ in data}
    rng=np.random.default_rng(seed)
    spare=np.random.default_rng(seed+1)
    rows=[]
    all_hits=[]
    made=[]
    for p,s,starts,aim,joins,t in data:
        pairs=donors(p,mode,sets,sheet)
        arr=np.array(option.draw(rng,spare,pairs,starts,aim,rule,"Short",joins))
        row,hit=counts(p,name,mode,rule,len(pairs),t,arr)
        rows.append(row+["-"]*3)
        all_hits.append(hit)
        made.append(arr)
    row,hit=counts("Together",name,mode,rule,"-",near.combine([v[-1] for v in data]),near.combine(made))
    bypage=np.sum(all_hits,axis=0)
    row.extend([bypage.sum(),bypage.max(),int(sum(hit&(bypage==0)))])
    return row,rows


def main():
    data=sample()
    rows=[]
    details=[]
    for name in ("All","Agreed"):
        sets=option.borrow.supply(name)
        for mode in ("Own","Other pages","Other sheets"):
            for rule in ("None","Fits"):
                row,rest=run(data,sets,name,mode,rule)
                if mode=="Own" and rule=="Fits":
                    assert row[-4]==(41 if name=="All" else 213)
                print(name,mode,rule,*row[-6:])
                rows.append(row)
                details.extend(rest)
    with (grid.ROOT/"meaning/room-away.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page pool mode rule n spread strip gap end start fake count space last first used a b c d e three four five total most none".split())
        for row in rows+details:
            assert len(row)==27
            w.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print(len(rows)+len(details))


if __name__=="__main__":
    main()
