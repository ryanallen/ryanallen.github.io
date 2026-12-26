"""Check last word size on measured and unmeasured paragraph lines.

    python tools/room-line-choice.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import re

src=importlib.import_module("room-washington")
N=2000


def lines():
    valid={p:x for p,x in src.dots.pages().items() if x[1]}
    boxes=src.dots.boxes.boxes(valid)
    limits={p:np.percentile([v[-1][2] for v in rows],90)-.05 for p,rows in src.voynich()}
    assert len(limits)==len(valid)==31
    for r in grid.read_voynich():
        p,l=r["page"],r["locus"]
        if r["unit"]!="P" or r["sequence"]:
            continue
        words=grid.words_of(r["body"],False)
        if len(words)<5:
            continue
        phase="End" if r["end"] else "Within"
        if p not in valid:
            yield p,"Other","Unknown",phase,words
            continue
        row=[boxes[p].get((l,j)) for j in range(1,len(words)+1)]
        if not row[-1] or words[-1]!=row[-1][0]:
            yield p,"Missing","Unknown",phase,words
            continue
        complete=all(v and w==v[0] for w,v in zip(words,row)) and all(a[1]<b[1] for a,b in zip(row,row[1:]))
        full=row[-1][2]/valid[p][3]>=limits[p]
        yield p,"Complete" if complete else "Partial","Full" if full else "Short",phase,words


def row(test,name,part,mode,pages,n,v):
    values=[test,name,part,mode,len(pages),n,v[0],*np.quantile(v[1:],[.025,.5,.975]),N,
            sum(v[1:]<=v[0]+1e-9),sum(v[1:]>=v[0]-1e-9)]
    return [round(float(x),6) if isinstance(x,float) else x for x in values]


def check(data,mode,rng):
    totals=defaultdict(lambda:np.zeros(N+1))
    pages=defaultdict(set)
    lines=defaultdict(int)
    sets=defaultdict(lambda:defaultdict(list))
    for p,key,size,phase,words in data:
        a=np.array([len(grid.eva_signs(w if mode=="Typed" else re.sub("ch|sh","C",w))) for w in words[1:]])
        dif=(len(a)*a-a.sum())/(len(a)-1)
        results=np.r_[dif[-1],rng.choice(dif,N)]
        groups=[key]
        if key!="Other":
            groups.append("Selected")
            if size!="Unknown":
                groups.extend([size,key+" "+size])
        for part in ("All",phase):
            for name in groups:
                totals[name,part]+=results
                lines[name,part]+=1
                pages[name,part].add(p)
            if key!="Other":
                sets["Selected",part][p].append((key=="Complete",dif[-1]))
                if size=="Full":
                    sets["Full",part][p].append((key=="Complete",dif[-1]))
    assert lines["Complete Full","All"]==280 and lines["Complete","All"]==379
    for k,v in sorted(totals.items()):
        yield row("Last",*k,mode,pages[k],lines[k],v/lines[k])
    for (group,part),by_page in sets.items():
        changes=np.zeros(N+1)
        chosen=set()
        n=0
        for p,items in by_page.items():
            take=sum(flag for flag,v in items)
            if not take:
                continue
            chosen.add(p)
            n+=take
            values=np.array([v for flag,v in items])
            changes[0]+=sum(v for flag,v in items if flag)
            idx=np.argsort(rng.random((N,len(values))),axis=1)[:,:take]
            changes[1:]+=values[idx].sum(axis=1)
        if n:
            yield row("Pick",group,part,mode,chosen,n,changes/n)


def main():
    data=list(lines())
    rng=np.random.default_rng(461)
    rows=[v for mode in ("Typed","Joined") for v in check(data,mode,rng)]
    with (grid.ROOT/"meaning/room-line-choice.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("test group part mode pages lines extra low mid high tries below above".split())
        w.writerows(rows)
    for r in rows:
        if r[3]=="Typed" and (r[2]=="All" or r[1] in ("Selected","Other","Full")):
            print(*r)
    print(len(rows))


if __name__=="__main__":
    main()
