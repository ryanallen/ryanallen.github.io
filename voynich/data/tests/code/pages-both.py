"""Check page sharing and the inside difference together at 35 words.

    python tools/pages-both.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("pages-limits")


def distance(training,x):
    center=training.mean(axis=0)
    scale=np.cov(training.T)
    delta=x-center
    return (delta*np.linalg.solve(scale,delta.T).T).sum(axis=-1)


def rows():
    meta,words=src.src.src.sample()
    lines=defaultdict(list)
    paras=defaultdict(list)
    for r in grid.read_voynich():
        if r["page"] in meta and r["unit"]=="P" and not r["sequence"]:
            ws=[w for w in grid.words_of(r["body"],False) if w.isalpha()]
            p=r["page"]
            if r["start"] or not paras[p]:
                paras[p].append([])
            if ws:
                lines[p].append(ws)
                paras[p][-1].extend(ws)
    assert all([w for par in paras[p] for w in par]==words[p] for p in meta)
    sets=defaultdict(list)
    for key,g,p,ws in src.src.sample():
        sets[meta[p[0]][:-1]].append(p)
    rng=np.random.default_rng(485)
    target={}
    for method in ("Book","Words","Lines","Paragraphs","Pages"):
        out=[]
        retries=0
        for key,ps in sorted(sets.items()):
            group=sorted(p for p in meta if meta[p][:-1]==key)
            data,how=(paras,"Lines") if method=="Paragraphs" else (lines,method)
            cases=[src.exchange(rng,group,data,how,35) for _ in range(2)]
            retries+=sum(c[1] for c in cases)
            v={p:np.vstack([c[0][p] for c in cases]) for p in group}
            for a,b,c,d in ps:
                out.append((meta[c][-1]-meta[b][-1]==1,(v[b]*v[c]).sum(axis=1),(v[a]*v[d]).sum(axis=1)))
        for name in ("All","Facing","Apart"):
            keep=[(i,o) for face,i,o in out if name in ("All","Facing" if face else "Apart")]
            i,o=np.mean(keep,axis=0)
            table=np.column_stack(((i+o)/2,i-o))
            if method=="Book":
                target[name]=table[0]
                continue
            train,check=np.split(table,2)
            obs=distance(train,target[name])
            controls=distance(train,check)
            fake=distance(train,train)
            yield [method,name,len(keep),*target[name],*train.mean(axis=0),obs,len(check),
                   sum(controls>=obs-1e-10),sum(controls>=np.quantile(fake,.95)),retries]


def main():
    with (grid.ROOT/"meaning/pages-both.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("method scope sheets shared diff avg lead dist tries far tail retries".split())
        for r in rows():
            out=[round(float(v),6) if isinstance(v,float) else v for v in r]
            w.writerow(out)
            print(*out)


if __name__=="__main__":
    main()
