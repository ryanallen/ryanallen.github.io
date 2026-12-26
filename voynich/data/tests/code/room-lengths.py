"""Separate number of typed signs and width per sign at the right margin.

    python tools/room-lengths.py sources/corpora
"""
import csv
import grid
import importlib
from collections import defaultdict
import numpy as np

ink=importlib.import_module("room-ink")
N=5000


def sample():
    selected={r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/room-sizes.tsv") if r["selected"]=="Yes"}
    hand={r["page"]:r["hand"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    assert len(selected)==31 and selected<=set(hand)
    data=ink.b.boxes(selected)
    for p in sorted(selected):
        coords=data[p]
        ends,unit=ink.rows(p,coords)
        inside,last=defaultdict(list),defaultdict(list)
        for line,x,y in ends:
            row={j:b for (k,j),b in coords.items() if k==line}
            assert row[max(row)][2]==x
            for j,(w,a,b,_) in row.items():
                if j>1:
                    group=last if j==max(row) else inside
                    group[w].append((b-a)/unit)
        assert sum(map(len,last.values()))==12
        yield p,hand[p],unit,inside,last


def pieces(inside,last,joined):
    def count(w):
        return len(ink.b.edge.signs({"body":w})) if joined else len(grid.eva_signs(w))
    def averages(d):
        return np.mean([(count(w),x) for w,v in d.items() for x in v],axis=0)
    ni,wi=averages(inside)
    nl,wl=averages(last)
    number=(nl-ni)*wi/ni
    remainder=nl*(wl/nl-wi/ni)
    assert abs(wl-wi-number-remainder)<1e-8
    return ni,nl,wi,wl,number,remainder


def paired(p,h,unit,inside,last,allpages,rng):
    others=defaultdict(list)
    for key,hand,scale,mid,final in allpages:
        if key!=p and hand==h:
            for w,v in mid.items():
                others[w].extend(v)
    away=[]
    results=[]
    for w,values in last.items():
        if w in others:
            away.extend(x-np.mean(others[w]) for x in values)
        if w not in inside:
            continue
        k=len(values)
        widths=np.array(values+inside[w])
        perm=rng.permuted(np.tile(widths,(N,1)),axis=1)
        n=len(ink.b.edge.signs({"body":w}))
        invented=rng.uniform(.6,1.4,(N,len(widths),n)).sum(axis=2)
        def compare(v):
            return v[:,:k].mean(axis=1)-v[:,k:].mean(axis=1)
        measured=compare(widths[None,:])[0]
        mixed=compare(perm)
        short=mixed-np.minimum(perm[:,:k],10/unit).mean(axis=1)
        results.append((k,measured,mixed,short,compare(invented)))
    if not results:
        return len(away),sum(away),0,None
    weights=[r[0] for r in results]
    diffs=[np.average(col,axis=0,weights=weights) for col in list(zip(*results))[1:]]
    return len(away),sum(away),sum(weights),diffs


def main():
    rng=np.random.default_rng(358)
    pages=list(sample())
    saved={p:paired(p,h,u,inside,last,pages,rng) for p,h,u,inside,last in pages}
    rows=[]
    for joined in [True,False]:
        groups=defaultdict(list)
        for p,h,u,inside,last in pages:
            widths=pieces(inside,last,joined)
            for group in ["Together","Hand "+h,p]:
                groups[group].append((p,widths,sum(map(len,inside.values()))))
        for group,entries in groups.items():
            values=np.mean([v for p,v,c in entries],axis=0)
            far,local=0,0
            cross=[]
            differences=[]
            for p,v,c in entries:
                m,s,k,d=saved[p]
                if m:
                    cross.append(s/m)
                    far+=m
                if k:
                    differences.append(d)
                    local+=k
            if differences:
                real,mix,short,random=[np.mean(col,axis=0) for col in zip(*differences)]
                extra=[real,N,int((mix<=real).sum()),int((mix>=real).sum()),np.median(short),np.median(random)]
            else:
                extra=["-"]*6
            row=["Joined" if joined else "Separate",group,len(entries),sum(c for p,v,c in entries),
                 len(entries)*12,*values,len(differences),local,*extra,len(cross),far,np.mean(cross) if cross else "-"]
            rows.append([round(float(x),5) if isinstance(x,float) else x for x in row])
            if not group.startswith("f"):
                print(*rows[-1])
    with (grid.ROOT/"meaning/room-lengths.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("letters group pages inside last ni nl wi wl number rest matched pairs same tries lower upper clipped dummy other eligible away".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
