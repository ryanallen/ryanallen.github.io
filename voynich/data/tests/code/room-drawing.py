"""Check line endings with visible space at the right of the word.

    python tools/room-drawing.py sources/corpora
"""
from collections import defaultdict
import contextlib
import csv
import grid
import importlib
import io
import numpy as np
import random

eyes=importlib.import_module("room-all-eyes")
N=5000


def sample():
    with contextlib.redirect_stdout(io.StringIO()):
        groups,prior,new,rows,errors=eyes.measure()
    source=prior|new
    data=[]
    for g in groups:
        take=[t for t in g if source[t][1]=="Clear"]
        if {t[4] for t in take}=={"Inside","Full"}:
            data.append([(t,source[t][0]) for t in take])
    return data,errors


def deck(groups):
    ends=[t for g in groups for t,w in g if t[4]=="Full"]
    assert len(ends)==37
    rng=random.Random(457)
    cards=[(t,"First") for t in ends]+[(t,"Repeat") for t in rng.sample(ends,7)]
    rng.shuffle(cards)
    return cards


def pictures():
    groups,_=sample()
    return [[t[0].resolve().as_uri(),t[1]-160,t[2],0,str(i)+" "+t[3]]
            for i,(t,k) in enumerate(deck(groups),1)]


def main():
    groups,errors=sample()
    cards=deck(groups)
    calls="EOOODXOOOOOODOOOOEOXEOOOEOOOOOOOOODOODDXOOOO"
    assert len(calls)==len(cards)
    grades={t:c for c,(t,k) in zip(calls,cards) if k=="First"}
    rows=[]
    for j,(c,(t,k)) in enumerate(zip(calls,cards),1):
        rows.append([k,j,t[0].stem,t[1],t[2],t[3],c,grades[t]]+["-"]*6)
        if k=="Repeat":
            print(*rows[-1][:8])
    rng=np.random.default_rng(457)
    data=defaultdict(list)
    for g in groups:
        g.sort(key=lambda v:v[0][4])
        n=sum(t[4]=="Full" for t,w in g)
        widths=np.array([w for t,w in g])
        idx=np.tile(np.arange(len(g)),(N+1,1))
        idx[1:]=rng.permuted(idx[1:],axis=1)
        x=np.log(widths[idx])
        fake=np.log(np.median(widths)+rng.choice(errors,(N,len(g)))*rng.choice([-1,1],(N,len(g))))
        for j in range(n):
            entry=x[:,j]-x[:,n:].mean(axis=1),fake[:,j]-fake[:,n:].mean(axis=1)
            data["All"].append(entry)
            data[grades[g[j][0]]].append(entry)
    for key,pairs in data.items():
        d=np.mean([v for v,f in pairs],axis=0)
        fake=np.mean([f for v,f in pairs],axis=0)
        row=["Score"]+["-"]*5+[key,"-",len(pairs),round(100*np.expm1(d[0]),6),N,
            sum(d[1:]<=d[0]+1e-9),sum(abs(d[1:])>=abs(d[0])-1e-9),sum(fake<=d[0]+1e-9)]
        rows.append(row)
        print(*row)
    with (grid.ROOT/"meaning/room-drawing.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind card file x y word call first n percent tries below either equal".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
