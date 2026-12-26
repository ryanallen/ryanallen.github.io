"""Check the right edge before filtering by spelling.

    python tools/room-edge-back.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("room-washington")
readers=importlib.import_module("labels-readers")
N=2000


lost=importlib.import_module("room-lost-words")
raw=lost.raw
reason=lost.reason


def sample():
    pages={p for p,v in src.dots.pages().items() if v[1]}
    assert len(pages)==31
    boxes=raw(pages)
    by_line=defaultdict(list)
    for loc,j in boxes:
        by_line[loc].append((loc,j))
    copies=[]
    for lines in (grid.read_voynich(),readers.read("IT2a-n.txt",pages),readers.read("RF1b-e.txt",pages)):
        bodies={}
        for r in lines:
            if r["page"] in pages and r["unit"]=="P" and not r["sequence"]:
                assert r["locus"] not in bodies
                bodies[r["locus"]]=r
        copies.append(bodies)
    for l,r in copies[0].items():
        versions=[grid.words_of(d[l]["body"],split) if l in d else []
                  for split in (False,True) for d in copies]
        first=versions[0]
        if len(first)>=5:
            box=boxes.get((l,len(first)))
            why=reason(first[-1],box)
            assert len(first)==max(j for loc,j in by_line[l])
            yield r["page"],r["end"],why,versions,box,[boxes[l,j] for j in range(1,len(first)+1)]

def locations():
    pages=src.dots.pages()
    limits={p:np.percentile([g[-1][2] for g in rows],90)-.05 for p,rows in src.voynich()}
    for p,end,why,versions,b,boxes in sample():
        width,height=pages[p][3:]
        w,t,x,y,u,z,match,fit=b
        assert fit[:1].isdigit() and 0<=int(x)<int(u)<=width and 0<=int(y)<int(z)<=height
        right=int(u)/width
        full=right>=limits[p]
        ordered=all(int(a[2])<int(c[2]) for a,c in zip(boxes,boxes[1:]))
        last=versions[0][-1]
        flags=["Any edge"]
        if ordered:
            flags.append("Ordered")
        if why=="Kept":
            flags.append("Strict")
        else:
            flags.append("Restored")
        if t.replace("+","")==last:
            flags.append("Letters")
        if all(v for v in versions) and len({(len(v),v[-1]) for v in versions})==1 and last.isalpha():
            flags.append("Agree")
        yield p,"Full" if full else "Short",flags,versions,end


def compare(data,j,rng):
    groups=defaultdict(list)
    for p,place,flags,versions,end in data:
        words=versions[j]
        if len(words)<3:
            continue
        a=np.array([len(grid.eva_signs(w)) for w in words[1:]])
        dif=(len(a)*a-a.sum())/(len(a)-1)
        v=np.r_[dif[-1],rng.choice(dif,N)]
        for key in flags:
            groups[place,key].append((p,v))
        groups[place,"End" if end else "Within"].append((p,v))
    for (place,key),items in groups.items():
        v=np.mean([x for p,x in items],axis=0)
        row=[("ZL","IT","RF")[j%3],"Closed" if j<3 else "Open",place,key,
             len(set(p for p,x in items)),len(items),v[0],*np.quantile(v[1:],[.025,.5,.975]),
             N,sum(v[1:]<=v[0]+1e-9),sum(v[1:]>=v[0]-1e-9)]
        yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def main():
    data=list(locations())
    assert len(data)==1228
    assert sum(place=="Full" and "Strict" in flags for p,place,flags,v,e in data)==739
    rng=np.random.default_rng(463)
    rows=[]
    for j in range(6):
        for row in compare(data,j,rng):
            rows.append(row)
            if not j or row[3]=="Any edge" or (row[2]=="Full" and row[3] in ("Agree","Restored")):
                print(*row)
    with (grid.ROOT/"meaning/room-edge-back.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy gaps place rule pages n extra low mid high tries below above".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
