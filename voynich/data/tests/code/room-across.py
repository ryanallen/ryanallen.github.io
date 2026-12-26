"""Compare early and late appearances of the same last word.

    python tools/room-across.py sources/corpora
"""
from collections import defaultdict
from itertools import combinations
import csv
import grid
import importlib
import numpy as np

others=importlib.import_module("room-others")
ink=others.ink
copies=others.length.links.copies
N=5000


def sample():
    rows=[r for r in others.samples() if r[0]=="Twenty"]
    pages={r[2] for r in rows}
    assert len(pages)==20 and pages<=ink.selected()
    boxes=ink.b.boxes(pages)
    texts=copies.copies(pages)
    meta={r["page"]:r["currier"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    merged=defaultdict(list)
    for src,part,p,l,w,n,width,end,_ in rows:
        words=[(grid.words_of(t.get(l,""),False) or ["-"])[-1] for t in texts]
        assert words[0]==w
        _,a,b,y=boxes[p][l,len(grid.words_of(texts[0][l],False))]
        merged[p,w].append((part,l,a,b,y,(b-a)/width,words))
    for (p,w),v in merged.items():
        if len(v)>1:
            yield p,meta[p],w,sorted(v,key=lambda a:a[4])


def check(items):
    rng=np.random.default_rng(401)
    hits=[]
    for p,style,w,v in items:
        widths=np.array([t[3]-t[2] for t in v])
        unit=v[0][5]
        assert np.allclose([t[5] for t in v],unit)
        free=rng.permuted(np.tile(widths,(N,1)),axis=1)
        fixed=np.tile(widths,(N,1))
        for label in ("First","Later"):
            idx=[i for i,t in enumerate(v) if t[0]==label]
            if idx:
                fixed[:,idx]=rng.permuted(fixed[:,idx],axis=1)
        for i,j in combinations(range(len(v)),2):
            a,b=v[i],v[j]
            tag=a[0] if a[0]==b[0] else "Across"
            both=all(q==w for q in a[6]+b[6])
            delta=(b[3]-a[3])/unit
            wide=(widths[j]-widths[i])/unit
            change=np.r_[wide,(free[:,j]-free[:,i])/unit,(fixed[:,j]-fixed[:,i])/unit]
            hits.append((p,style,tag,both,w,a,b,unit,delta,wide,change*delta/len(v),len(v)))
    return sorted(hits,key=lambda t:-abs(t[-2][0]))


def main():
    pairs=check(sample())
    results=[]
    for part in ("All","First","Later","Across"):
        for group in ("All","A","B","Agreed"):
            subset=[r for r in pairs if (r[2]==part or part=="All")
                    and (group in (r[1],"All") or group=="Agreed" and r[3])]
            if not subset:
                continue
            end,width=np.array([r[8:10] for r in subset]).T
            score=np.sum([r[10] for r in subset],axis=0)
            a,b=score[1:N+1],score[N+1:]
            row=[part,group,len(subset),sum(end*width<0),sum(end*width==0),sum(end*width>0),
                 end.mean(),width.mean(),score[0],a.mean(),sum(a<=score[0]+1e-10),
                 b.mean(),sum(b<=score[0]+1e-10),N]
            results.append(row+["-"]*13)
            print(*[round(float(x),4) if isinstance(x,float) else x for x in row])
    for i,(p,style,tag,both,w,a,b,unit,delta,wide,c,n) in enumerate(pairs,1):
        row=[tag,style,"-","-","-","-",delta,wide,c[0]]+["-"]*5
        row+=[i,w,a[1],b[1],a[2],a[3],a[4],b[2],b[3],b[4],unit," / ".join(a[6])," / ".join(b[6])]
        if i<=4:
            print(*row)
        results.append(row)
    with (grid.ROOT/"meaning/room-across.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("part group pairs negative ties positive end width product avg low kept below tries rank word upper lower x y h a b j unit first second".split())
        for row in results:
            w.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
    print(len(results))


if __name__=="__main__":
    main()
