"""Compare the same spellings before and after fitting the word boxes.

    python tools/room-original.py sources/corpora
"""
from collections import defaultdict
import csv
import difflib
import grid
import importlib
import json
import numpy as np
import statistics as st

frame=importlib.import_module("stack-frame")
lengths=importlib.import_module("room-lengths")
ink=lengths.ink


def original(p,lines,coord):
    assert p in {r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    words,rect=json.loads((frame.base/f"{p}.js").read_text(encoding="utf8"))
    ours=[(k,j,w) for k,line in lines.items() for j,w in enumerate(line,1)]
    match=difflib.SequenceMatcher(None,[w for k,j,w in ours],[words[b[0]][0] for b in rect],autojunk=False)
    result={}
    for a,b,n in match.get_matching_blocks():
        for i in range(n):
            k,j,w=ours[a+i]
            if (k,j) not in coord or coord[k,j][0]!=w:
                continue
            result[k,j]=(rect[b+i][3],n>=5 and 0<i<n-1)
    return result


def data():
    info={r["page"]:r["hand"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    keys={r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/room-sizes.tsv") if r["selected"]=="Yes"}
    assert len(keys)==31 and keys<=set(info)
    bypage=defaultdict(dict)
    for r in grid.read_voynich():
        if r["page"] in keys and r["unit"]=="P":
            bypage[r["page"]][r["locus"]]=grid.words_of(r["body"],False)
    coords=ink.b.boxes(keys)
    for p in sorted(keys):
        page=bypage[p]
        coord=coords[p]
        ends,unit=ink.rows(p,coord)
        raw=original(p,page,coord)
        selected=[]
        for loc,x,y in ends:
            line=page[loc]
            assert coord[loc,len(line)][2]==x
            for j,w in enumerate(line,1):
                if j==1 or (loc,j) not in coord:
                    continue
                spelling,a,b,_=coord[loc,j]
                assert spelling==w
                old,strict=raw.get((loc,j),(None,False))
                selected.append((loc,j,w,len(line)-j,(b-a)/unit,old,strict))
        scale=st.median(old/len(ink.b.edge.signs({"body":w})) for _,_,w,steps,f,old,_ in selected if old and steps>0)
        yield p,info[p],unit,scale,selected


def compare(unit,scale,items,steps,strict,rng):
    mid,end=defaultdict(list),defaultdict(list)
    for loc,j,w,g,f,old,ok in items:
        if g<steps or old is None or (strict and not ok):
            continue
        (end if g==steps else mid)[w].append([f,old/scale])
    counts=[]
    for w,v in end.items():
        if w not in mid:
            continue
        m=len(v)
        xy=np.array(v+mid[w])
        mixed=rng.permuted(np.tile(xy[:,1],(5000,1)),axis=1)
        truth=xy[:m].mean(axis=0)-xy[m:].mean(axis=0)
        diff=mixed[:,:m].mean(axis=1)-mixed[:,m:].mean(axis=1)
        cut=diff-np.minimum(mixed[:,:m],10/unit).mean(axis=1)
        counts.append([m,truth,diff,cut])
    if counts:
        weights=[r[0] for r in counts]
        return sum(weights),*[np.average(x,axis=0,weights=weights) for x in list(zip(*counts))[1:]]


def main():
    pages=list(data())
    rng=np.random.default_rng(359)
    output=[]
    for steps in [0,1]:
        for strict in [False,True]:
            groups=defaultdict(list)
            for p,hand,unit,scale,items in pages:
                row=compare(unit,scale,items,steps,strict,rng)
                if row:
                    for name in ["Together","Hand "+hand,p]:
                        groups[name].append(row)
            for name,results in groups.items():
                n,values,mixed,cut=zip(*results)
                fitted,source=np.mean(values,axis=0)
                null=np.mean(mixed,axis=0)
                output.append(["Last" if steps==0 else "One before","Neighbors" if strict else "All matches",
                               name,len(n),sum(n),round(fitted,5),round(source,5),len(null),
                               int((null<=source+1e-10).sum()),int((null>=source-1e-10).sum()),
                               round(np.median(np.mean(cut,axis=0)),5)])
                if name=="Together":
                    print(*output[-1])
    with (grid.ROOT/"meaning/room-original.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("position rule group pages pairs fitted source mixes low high clipped".split())
        w.writerows(output)
    print(len(output))


if __name__=="__main__":
    main()
