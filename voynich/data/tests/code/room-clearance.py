"""Check pairs at similar line lengths and horizontal positions.

    python tools/room-clearance.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

strips=importlib.import_module("room-strips")
N=2000


def sample():
    valid=strips.dots.pages()
    pos=strips.dots.boxes.boxes(valid)
    lines={r["locus"]:grid.words_of(r["body"],False) for r in grid.read_voynich()
           if r["page"] in valid and r["unit"]=="P" and not r["sequence"]}
    for p,(s,old,file,width,height) in valid.items():
        if not old:
            continue
        pool=defaultdict(list)
        for (l,j),(w,a,b,y) in pos[p].items():
            if l in lines and 1<j<len(lines[l]) and lines[l][j-1]==w:
                pool[w].append((a,b,y,l,j))
        lo,hi=np.percentile([i[2] for g in pool.values() for i in g],[10,90])
        def third(y):
            return min(2,max(0,int(3*(y-lo)/(hi-lo))))
        kept=defaultdict(list)
        with Image.open(file) as im:
            assert im.size==(width,height)
            arr=np.asarray(im.convert("L"))
            for w,v in sorted(pool.items()):
                if len({third(r[2]) for r in v})<2:
                    continue
                for a,b,y,l,j in v:
                    base=strips.measure(arr,a,b,y,43,5)
                    if not base:
                        continue
                    u,v=pos[p].get((l,j-1)),pos[p].get((l,j+1))
                    if not u or not v or not u[1]+u[2]<a+b<v[1]+v[2]:
                        continue
                    t=(a+b-u[1]-u[2])/(v[1]+v[2]-u[1]-u[2])
                    center=u[3]+t*(v[3]-u[3])
                    other=strips.measure(arr,a,b,center,43,5)
                    room=v[1]-u[2]
                    if other and room>0:
                        kept[w].append((l,third(y),len(lines[l]),(width-b)/width,room,other[0],a-u[2],v[1]-b))
        yield p,s,old,kept



def compare(g,rng):
    pairs=[(i,j) for i,v in enumerate(g) for j,u in enumerate(g) if v[1]==2 and u[1]==0 and v[0]!=u[0]]
    if not pairs:
        return
    a,b=np.array(pairs).T
    count,pos,room,ink,before,after=np.array([r[2:] for r in g]).T
    ids=np.tile(np.arange(len(g)),(N+1,1))
    ids[1:]=rng.permuted(ids[1:],axis=1)
    plain=ink[ids]
    crowded=plain*room/np.exp(np.log(room).mean())
    near=abs(count[a]-count[b])<=1
    exact=count[a]==count[b]
    margin=abs(pos[a]-pos[b])<=.10
    similar=abs(np.log(room[a]/room[b]))<=np.log(1.15)
    sides=(abs(before[a]-before[b])<=10)&(abs(after[a]-after[b])<=10)
    for key,use in [("All",near|~near),("One word",near),("Same count",exact),("Position",margin),
                    ("Both",near&margin),("Room",similar),("Both and room",near&margin&similar),
                    ("Exact and room",exact&margin&similar),("Both gaps",sides),("All three",near&margin&sides)]:
        if not use.any():
            continue
        i,j=a[use],b[use]
        def rate(v):
            return ((v[:,i]>v[:,j])+.5*(v[:,i]==v[:,j])).mean(axis=1)
        yield key,len(i),np.stack([rate(plain),rate(crowded)])


def main():
    rng=np.random.default_rng(439)
    data=defaultdict(lambda:defaultdict(list))
    sizes=defaultdict(int)
    nums=defaultdict(int)
    for p,s,old,groups in sample():
        use=defaultdict(list)
        for g in groups.values():
            for key,n,v in compare(g,rng):
                use[key].append(v)
                nums[key]+=n
                sizes[key]+=1
        for key,entries in use.items():
            data[key][s].append(np.mean(entries,axis=0))
    rows=[]
    for name,sheets in data.items():
        real,fake=np.mean([np.mean(v,axis=0) for v in sheets.values()],axis=0)
        row=[name,len(sheets),sum(map(len,sheets.values())),sizes[name],nums[name],real[0],N]
        for v in (real[1:],fake[1:]):
            row.extend([*np.quantile(v,[.025,.5,.975]),sum(v>=real[0]-1e-9),sum(v<=real[0]+1e-9)])
        rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
        print(*rows[-1])
    with (grid.ROOT/"meaning/room-clearance.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule sheets pages types pairs score tries low mid high above below lower usual upper more less".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
