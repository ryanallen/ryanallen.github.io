"""When one word ends two lines, do the inner words change size too?

    python tools/room-inside.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from collections import defaultdict
from itertools import combinations

across=importlib.import_module("room-across")
ink=across.ink
N=5000


def inner(samples):
    pages={p for p,*_ in samples}
    boxes=ink.b.boxes(pages)
    locs={a[1] for _,_,_,v in samples for a in v}
    out={}
    for p in sorted(pages):
        for line in grid.read_page(p,(grid.TEXT/(p+".txt")).read_text(encoding="utf8"),{}):
            l=line["locus"]
            if l not in locs:
                continue
            widths=[]
            each=defaultdict(list)
            words=grid.words_of(line["body"],False)
            for i,w in enumerate(words[1:-1],2):
                box=boxes[p].get((l,i))
                if not box or box[0]!=w:
                    continue
                size=len(ink.b.edge.signs({"body":w}))
                if size:
                    widths.append((box[2]-box[1])/size)
                    each[w].append(box[2]-box[1])
            out[l]=(np.median(widths) if widths else None,len(widths),
                    {w:np.mean(a) for w,a in each.items()})
    assert set(out)==locs
    return out


def pairs(samples,info,minimum):
    rng=np.random.default_rng(403)
    for p,style,w,v in samples:
        use=[a for a in v if info[a[1]][1]>=minimum]
        if len(use)<2:
            continue
        unit=v[0][5]
        width=np.array([a[3]-a[2] for a in use])
        size=np.array([info[a[1]][0] for a in use])
        both=np.array([width/unit,size/unit,width/size])
        idx=rng.permuted(np.tile(np.arange(len(use)),(N,1)),axis=1)
        shuffled=np.r_[np.arange(len(use))[None,:],idx]
        for i,j in combinations(range(len(use)),2):
            a,b=use[i],use[j]
            tag=a[0] if a[0]==b[0] else "Across"
            x,y=info[a[1]][2],info[b[1]][2]
            common=sorted(set(x)&set(y))
            exact=np.mean([(y[t]-x[t])/unit for t in common]) if common else None
            change=both[:,shuffled[:,j]]-both[:,shuffled[:,i]]
            yield tag,p,w,a[1],b[1],(b[3]-a[3])/unit,change,len(use),common,exact


def main():
    samples=list(across.sample())
    info=inner(samples)
    rows=[]
    for n in (1,3,5):
        values=list(pairs(samples,info,n))
        for part in ("All","Across","First","Later"):
            group=[r for r in values if part=="All" or r[0]==part]
            if not group:
                continue
            for k,measure in enumerate(("Word","Middle","Adjusted")):
                change=np.array([r[6][k] for r in group])
                delta=np.array([r[5] for r in group])
                weight=delta/np.array([r[7] for r in group])
                score=(change*weight[:,None]).sum(axis=0)
                v=change[:,0]*delta
                row=[n,part,measure,len(group),len(set(r[1] for r in group)),
                     len(set(t for r in group for t in r[3:5])),delta.mean(),change[:,0].mean(),
                     sum(v<0),sum(v==0),sum(v>0),score[0],score[1:].mean(),
                     sum(score[1:]<=score[0]+1e-10),N]
                rows.append(row+["-"]*6)
                if part in ("All","Across"):
                    print(*[round(float(v),4) if isinstance(v,float) else v for v in row])
        if n==1:
            for tag,p,w,a,b,d,change,size,common,exact in values:
                if common:
                    rows.append([n,tag,"Same inside"]+["-"]*3+[d,change[0,0]]+["-"]*7+
                                [w,a,b,", ".join(common),exact,change[2,0]])
                    print(tag,a,b,w,common,round(exact,4),round(change[0,0],4))
    with (grid.ROOT/"meaning/room-inside.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("minimum part measure pairs pages lines end width negative ties positive score mean low tries word upper lower inside change adjusted".split())
        for r in rows:
            w.writerow([round(float(x),6) if isinstance(x,float) else x for x in r])
    print(len(rows))


if __name__=="__main__":
    main()
