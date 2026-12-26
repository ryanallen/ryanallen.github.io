"""Test enclosed area at fixed word positions after excluding the earlier pictures.

    python tools/stack-light-boxes.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

light=importlib.import_module("stack-light")
triples=light.triples
reader=triples.reader
boxes=triples.boxes
N=10000

def cases():
    used={(l,j) for p,l,j,w,u,x,y in light.ink.sample()+light.sample()}
    meta=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    valid={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"
           and r["page"] in reader.t.DEV and r["hand"] in ("2","3") and r["currier"]=="B"
           and r["page"]!="f111v"}
    pages={p for p in valid if [r["page"] for r in meta if p in r["images"].split(";")]==[p]
           and any(r["page"]==p and r["images"]==p for r in meta)}
    pos=boxes.boxes(pages)

    def words(rows):
        return {r["locus"]:grid.words_of(r["body"],False) for r in rows if r["page"] in pages
                and r["unit"]=="P" and not r["sequence"]}
    z=words(grid.read_voynich())
    t=words(reader.read("IT2a-n.txt",pages))
    rf=words(reader.read("RF1b-e.txt",pages))
    pool=defaultdict(list)
    for l in sorted(set(z)&set(t)&set(rf)):
        p=l.split(".")[0]
        if not len(z[l])==len(t[l])==len(rf[l]):
            continue
        for j,(w,v,u) in enumerate(zip(z[l],t[l],rf[l]),1):
            if (l,j) in used or not w.endswith("dy") or w.count("d")!=1 or len(w)<3 or "?" in w:
                continue
            if w!=v or u.replace("@152","d")!=w:
                continue
            box=pos[p].get((l,j))
            if box and box[0]==w:
                pool[p,w].append((p,l,j,w,u,round(box[2]-0.35*(box[2]-box[1])),round(box[3])))
    return {k:g for k,g in pool.items() if len({v[4] for v in g})==2 and len({v[1] for v in g})>=2}


def compare(g,arr,rng):
    values=[]
    for p,l,j,w,u,x,y in g:
        patch=arr[y-21:y+22,x-17:x+18]
        if patch.shape!=(43,35):
            raise ValueError((l,j))
        ink=patch<np.mean(np.percentile(patch,[10,90]))
        area=light.ink.measure(arr,x,y)[1] if ink.any() else 0
        values.append((l,int("@152" in u),area))
    lines,labels,v=map(np.array,zip(*values))
    flags=np.tile(labels,(N+1,1))
    flags[1:]=rng.permuted(flags[1:],axis=1)
    num=flags@v
    a,b=sum(labels),len(labels)-sum(labels)
    simple=num/a-(v.sum()-num)/b
    total=simple*a*b
    count=np.full(N+1,a*b)
    for line in sorted(set(lines)):
        idx=lines==line
        if idx.sum()<2:
            continue
        q=flags[:,idx]
        s=q.sum(axis=1)
        total-=(q@v[idx])*idx.sum()-v[idx].sum()*s
        count-=s*(idx.sum()-s)
    assert count.min()>0
    return (len(g),int(a),sum(v==0),np.stack([total/count,simple]))


def main():
    data=cases()
    files=triples.paths(data.values())
    meta={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    rng=np.random.default_rng(435)
    pages=defaultdict(lambda:defaultdict(list))
    for p,path in files.items():
        with Image.open(path) as im:
            arr=np.asarray(im.convert("L"))
        for (q,w),g in sorted(data.items()):
            if p==q:
                key="First two" if w in ("chedy","shedy") else "Other words"
                pages[key][p].append(compare(g,arr,rng))
    rows=[]
    for key,group in sorted(pages.items()):
        sheets=defaultdict(list)
        for p,values in group.items():
            sheets[meta[p]].append(np.mean([v[3] for v in values],axis=0))
        counts=np.sum([v[:3] for values in group.values() for v in values],axis=0)
        mat=np.array([np.mean(items,axis=0) for items in sheets.values()])
        for j,name in enumerate(("Different lines","All")):
            v=mat[:,j,:].mean(axis=0)
            drops=(v[0]*len(mat)-mat[:,j,0])/(len(mat)-1) if len(mat)>1 else ["-"]
            row=[key,name,len(sheets),len(group),sum(map(len,group.values())),*counts,v[0],min(drops),max(drops),
                 *np.quantile(v[1:],[.025,.5,.975]),N,sum(v[1:]<=v[0]+1e-9),sum(abs(v[1:])>=abs(v[0])-1e-9)]
            rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/stack-light-boxes.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group test sheets pages spellings words marked empty diff least most low mid high tries below either".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
