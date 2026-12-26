"""Compare the two sides of each measured space on the same lines.

    python tools/room-sides.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import itertools
import numpy as np

last=importlib.import_module("room-lastink")


def sides(p,l,a,b,old_a,old_b,u):
    diff=(b-a)-(old_b-old_a)
    assert diff==(b-old_b)-(a-old_a)
    return [p,l,u,old_b-old_a,b-a,a-old_a,b-old_b,diff]


def read():
    seen,checks=last.measures()
    ends,_=last.eleven.measure()
    coords=last.eleven.ink.b.boxes(seen)
    for p,lines in sorted(seen.items()):
        for l,(width,space,u) in lines.items():
            j=max(i for k,i in coords[p] if k==l)
            b=ends[p][l][0]-width
            old_b=coords[p][l,j][1]
            before=coords[p].get((l,j-1))
            if before is None or space is None:
                yield [p,l,u,old_b-before[2] if before else "-",space if space is not None else "-",
                       "-",b-old_b,"-"]
            else:
                yield sides(p,l,b-space,b,before[2],old_b,u)


def main():
    sheet={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    data=list(read())
    both=[r for r in data if r[7]!="-"]
    names=Counter("Missing" if r[3]=="-" else "Overlap" if r[3]<0 else "Touch" if not r[3] else "Space" for r in data)
    print(names,len(both))
    groups={"Readable":both,"No overlaps":[r for r in both if min(r[3:5])>=0],
            "Both positive":[r for r in both if min(r[3:5])>0],
            "Within half":[r for r in both if max(map(abs,r[5:7]))<=r[2]/2],
            "Touching":[r for r in both if r[3]==0],
            "Overlapping":[r for r in both if r[3]<0]}
    out=[]
    for title,selected in groups.items():
        pages=defaultdict(list)
        for p,l,u,*v in selected:
            pages[p].append(np.array(v)/u)
        keys=sorted(pages)
        if not keys:
            continue
        x=np.array([np.mean(pages[p],axis=0) for p in keys])
        diff=x[:,-1]
        reduced=[np.delete(diff,i).mean() for i in range(len(keys))] if len(keys)>1 else []
        sheets=sorted({sheet[p] for p in keys})
        signs=np.array(list(itertools.product([-1,1],repeat=len(sheets))))
        mix=signs[:,[sheets.index(sheet[p]) for p in keys]]@diff/len(keys)
        row=[title,"-","-",*np.mean(x,axis=0),len(selected),len(keys),int(sum(diff>0)),
             min(reduced) if reduced else "-",max(reduced) if reduced else "-",len(mix),int((mix>=diff.mean()-1e-10).sum())]
        out.append(row)
        print(*[round(float(a),5) if isinstance(a,float) else a for a in row])
    for r in last.measures()[1]:
        if r[2]=="Drawing":
            a,b=int(r[5]),int(r[6])
            out.extend([sides("Shift",r[1],a,b,a+7,b+7,1)+["-"]*7,
                        sides("Padding",r[1],a,b,a+6,b-6,1)+["-"]*7])
    out.extend([r+["-"]*7 for r in data])
    with (grid.ROOT/"meaning/room-sides.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line unit box ruler previous start change n pages positive lowest highest trials tail".split())
        for row in out:
            w.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print(len(out))


if __name__=="__main__":
    main()
