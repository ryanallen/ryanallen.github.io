"""Compare the sizes of repeated words at different heights on the page.

    python tools/room-down.py sources/corpora
"""
import csv
from collections import defaultdict
import difflib
import grid
import importlib
import json
import numpy as np

orig=importlib.import_module("room-original")
N=2000


def source(details=False):
    listed=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    info={r["page"]:r for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    pages={p for p in info if [r["page"] for r in listed if p in r["images"].split(";")]==[p]
           and any(r["page"]==p and r["images"]==p for r in listed)}
    earlier={r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/room-sizes.tsv") if r["selected"]=="Yes"}
    assert len(earlier)==31 and earlier<=set(info)
    text=defaultdict(dict)
    for r in grid.read_voynich():
        if r["page"] in pages and r["unit"]=="P" and not r["sequence"]:
            text[r["page"]][r["locus"]]=grid.words_of(r["body"],False)
    for p,lines in sorted(text.items()):
        path=orig.frame.base/f"{p}.js"
        if not path.exists():
            continue
        words,boxes=json.loads(path.read_text(encoding="utf8"))
        ours=[(l,j,w) for l,row in lines.items() for j,w in enumerate(row,1)]
        match=difflib.SequenceMatcher(None,[w for l,j,w in ours],[words[b[0]][0] for b in boxes],autojunk=False)
        groups=defaultdict(list)
        centers=defaultdict(list)
        for a,b,n in match.get_matching_blocks():
            for i in range(n):
                l,j,w=ours[a+i]
                _,x,y,width,height=boxes[b+i][:5]
                if min(width,height)>0:
                    centers[l].append(y+height/2)
                    if j in (1,len(lines[l])) or not w:
                        continue
                    groups[w].append((l,y+height/2,np.log(width),np.log(height)))
        groups={w:v for w,v in groups.items() if len({item[0] for item in v})>1}
        if groups:
            block=(groups,centers) if details else list(groups.values())
            yield p,info[p]["sheet"],info[p]["hand"],p in earlier,block


def estimates(groups,rng):
    all_y=np.array([row[1] for g in groups for row in g])
    low,high=np.quantile(all_y,[.1,.9])
    if high<=low:
        return
    den=np.zeros(2)
    num=np.zeros((2,N+1,2))
    for g in groups:
        y,w,h=np.array([t[1:] for t in g]).T
        yy=np.stack([y/(high-low),y>=(low+high)/2])
        yy-=yy.mean(axis=1,keepdims=True)
        den+=(yy**2).sum(axis=1)
        idx=np.tile(np.arange(len(g)),(N+1,1))
        idx[1:]=rng.permuted(idx[1:],axis=1)
        num[:,:,0]+=yy@w[idx].T
        num[:,:,1]+=yy@h[idx].T
    for j,name in enumerate(("Slope","Halves")):
        if den[j]>1e-8:
            w,h=num[j].T/den[j]
            yield name,np.stack([w,h,w-h])


def main():
    rng=np.random.default_rng(416)
    data=defaultdict(list)
    for p,s,hand,old,groups in source():
        words=sum(map(len,groups))
        lines=len({r[0] for g in groups for r in g})
        if lines<6 or words<10:
            continue
        for rule,scores in estimates(groups,rng):
            for limit in ("6 lines and 10 words","12 lines and 20 words"):
                if limit.startswith("12") and (lines<12 or words<20):
                    continue
                for split in ("All","Hand "+hand,"Front" if p.endswith("r") else "Back"):
                    data["First" if old else "Others",limit,split,rule].append((p,s,words,scores))
    out=[]
    for key,entries in sorted(data.items()):
        sheets=defaultdict(list)
        for p,s,n,score in entries:
            sheets[s].append(score)
        by_page=[e[3] for e in entries]
        by_sheet=[np.mean(v,axis=0) for v in sheets.values()]
        for unit,values in [("Page",by_page),("Sheet",by_sheet)]:
            for j,name in enumerate(("Width","Height","Width over height")):
                scores=np.array(values)[:,j,:]
                v=scores.mean(axis=0)
                r=[*key,unit,name,len(entries),len(sheets),sum(e[2] for e in entries),
                   sum(scores[:,0]>0),v[0],100*np.expm1(v[0]),*np.quantile(v[1:],[.025,.5,.975]),
                   N,sum(v[1:]>=v[0]-1e-10),sum(v[1:]<=v[0]+1e-10)]
                out.append([round(float(x),6) if isinstance(x,float) else x for x in r])
                if key[2]=="All" and unit=="Sheet" and key[1].startswith("12"):
                    print(*out[-1])
    with (grid.ROOT/"meaning/room-down.tsv").open("w",encoding="utf8",newline="") as f:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("set limit group test unit measure pages sheets words pos log percent low mid high tries above below".split())
        writer.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
