"""Compare both limits of each word with their fitted coordinates.

    python tools/room-misses.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

views=importlib.import_module("room-views")


def main():
    deck=grid.read_tsv(grid.ROOT/"meaning/room-tape.tsv")
    coords=views.source.ink.b.boxes({r["page"] for r in deck if r["page"]!="Drawn"})
    data=defaultdict(dict)
    rows=[]
    for r in deck:
        if r["page"]=="Drawn" or r["repeat"]!="-":
            continue
        p=r["page"]
        w,l,b,y=coords[p][r["line"],int(r["number"])]
        assert w==r["word"]
        origin=round((l+b)/2)-int(r["offset"])-180
        a=origin+int(r["left"])
        z=origin+int(r["right"])
        size=(z-b)-(a-l)
        assert size==int(r["difference"])
        assert (b+10)-(l+10)==b-l
        assert (b-10)-l==b-l-10
        pos=r["position"]
        data[p][pos]=np.array([a-l,z-b,z-a,b-l])
        rows.append([p,pos,r["card"],r["line"],w,l,b,a,z,a-l,z-b,size])
    worst=[r[0] for r in sorted(rows,key=lambda r:-abs(r[-1]))[:2]]
    for skip in [[],worst]:
        vals=np.array([[v["Last"],v["Inside"]] for p,v in data.items() if p not in skip])
        print("Skip",skip,"n",len(vals))
        print("Last and inside",vals.mean(axis=0))
        delta=vals[:,0]-vals[:,1]
        print("Difference",delta.mean(axis=0),np.median(delta,axis=0))
        print("Error in contrast",(delta[:,2]-delta[:,3]).mean())
        print("Miss by at least 40 on right",np.sum(vals[:,:,1]>=40,axis=0))
    with (grid.ROOT/"meaning/room-misses.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page position view line word start end ink limit left right width".split())
        w.writerows(sorted(rows,key=lambda r:-abs(r[-1])))
    print(len(rows))


if __name__=="__main__":
    main()
