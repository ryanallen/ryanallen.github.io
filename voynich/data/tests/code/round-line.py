"""Compare the height of two round openings along one line and on other lines."""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

height=importlib.import_module("round-height")


def positions():
    pages=height.eligible()
    boxes=height.triples.boxes.boxes(pages)
    letters=defaultdict(list)
    for r in height.read(pages,"letters.tsv"):
        letters[r["locus"]].append((r["eva"],float(r["x0"]),float(r["x1"]),float(r["score"])))
    pool=defaultdict(list)
    for r in grid.read_voynich():
        p,l=r["page"],r["locus"]
        if p not in pages or r["unit"]!="P" or r["sequence"]:
            continue
        words=grid.words_of(r["body"],False)
        seq=letters[l]
        if "".join(s[0] for s in seq)!="".join(words) or len(seq)!=sum(map(len,words)):
            continue
        i=0
        refs=[]
        targets=[]
        for j,w in enumerate(words,1):
            i+=len(w)
            box=boxes[p].get((l,j))
            if not box or box[0]!=w:
                continue
            if "o" not in w:
                refs.append(((box[1]+box[2])/2,box[3]))
                continue
            mark,lo,hi,err=seq[i-len(w)+w.index("o")]
            x=(lo+hi)/2
            if mark=="o" and box[1]<x<box[2] and err<=2:
                targets.append((l,j,w,x,box[3],0,lo,hi,0))
        if len(refs)>=3 and len(targets)>=2:
            a,b=min(refs)[0],max(refs)[0]
            targets=[r for r in targets if a<r[3]<b]
            if b-a>=250 and len(targets)>=2:
                pool[p].append((refs,targets))
    return pool


def offsets(arr,source,rng):
    rows=[]
    for refs,targets in source:
        x,y=np.array(refs).T
        t=(x-x.min())/np.ptp(x)
        design=np.column_stack((np.ones_like(t),t))
        inv=np.linalg.pinv(design)
        beta=inv@y
        residual=y-design@beta
        if abs(beta[1])/np.ptp(x)>.15 or abs(residual).max()>25:
            continue
        # Allow the invented line to make errors in the reference fit too.
        scale=np.sqrt(residual@residual/(len(refs)-2))
        fake=inv@rng.normal(0,scale,len(refs))
        for row in targets:
            result=height.hole(arr,row,.5)
            if not result:
                continue
            f=(row[3]-x.min())/np.ptp(x)
            z=result[1]-(beta[0]+f*beta[1])
            if abs(z)>36:
                continue
            rows.append((row[0],row[3],int(5*f),z,fake[0]+f*fake[1]))
    return rows


def paired(rows,rng):
    out=defaultdict(list)
    if not rows:
        return out
    groups=defaultdict(list)
    artificial=rng.permutation([r[3] for r in rows])
    for (line,x,where,v,e),u in zip(rows,artificial):
        groups[line].append((x,where,v,u-e))
    for line,g in sorted(groups.items()):
        if len(g)<2:
            continue
        g.sort()
        near=min(zip(g,g[1:]),key=lambda pair:pair[1][0]-pair[0][0])
        for which,((x,a,v,m),(y,b,w,n)) in [("Near",near),("Far",(g[0],g[-1]))]:
            if which=="Far" and len(g)<3:
                continue
            right=[(val,sim) for l,h in groups.items() if l!=line for _,k,val,sim in h if k==b]
            if len(right)<2:
                continue
            drawn=np.array(right)[rng.integers(len(right),size=1000)]
            actual=abs(v-np.r_[w,drawn[:,0]])
            dummy=abs(m-np.r_[n,drawn[:,1]])
            for kind,data in [("Writing",actual),("Independent",dummy)]:
                out[which,kind].append((y-x,data))
    return out


def rows():
    pages=height.eligible()
    pool=positions()
    files=height.triples.paths([[(p,) for p in pool]])
    assert set(files)==set(pool)<=set(pages)
    rng=np.random.default_rng(516)
    data=defaultdict(list)
    for p,path in sorted(files.items()):
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        rows=offsets(arr,pool[p],rng)
        for (which,kind),pairs in paired(rows,rng).items():
            data[pages[p],which,kind].append((len(pairs),np.mean([d for d,_ in pairs]),
                                               np.mean([v for _,v in pairs],axis=0)))
    for key,group in sorted(data.items()):
        values=np.mean([v for _,_,v in group],axis=0)
        yield [*key,len(group),sum(n for n,_,_ in group),np.mean([d for _,d,_ in group]),
               values[0],values[1:].mean(),*np.quantile(values[1:],[.025,.975]),sum(values[1:]<=values[0])]


if __name__=="__main__":
    sample=[(i,x,2,i,0) for i in range(3) for x in [10,30,80]]
    toy=paired(sample,np.random.default_rng(0))
    assert all(d==20 and a[0]==0 and min(a[1:])>0 for d,a in toy["Near","Writing"])
    assert len(toy["Far","Writing"])==3
    with (grid.ROOT/"meaning/round-line.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("hand pair kind pages lines span distance mixed low high closer".split())
        for row in rows():
            row=[round(float(x),5) if isinstance(x,float) else x for x in row]
            wr.writerow(row)
            print(*row)
