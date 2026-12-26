"""Where do the centers of the automatic loop windows fall?

    python tools/labels-centers.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
import random

auto=importlib.import_module("labels-auto")
cards=auto.cards


def fresh():
    data=auto.fresh()
    random.Random(423).shuffle(data)
    offsets=[[-11,-5],[-2,-5],[-18,-4],[8,-5],[-11,-4],[-14,-9],[-7,-7],[23,-7],[-18,8],[-6,-5],[1,-6],[-3,2],[-4,-9],[-16,-4],[3,7],[1,-6],[-6,-6],[-10,-4],[-20,-25],[-4,-7]]
    assert len(data)==len(offsets)
    return [(k,p,l,j,w,x+10+a,y+7+b) for (k,p,l,j,w,x,y),(a,b) in zip(data,offsets)]


def main():
    rng=np.random.default_rng(423)
    rows=[]
    for label,orig,sample in [("Earlier",cards.choose(),list(dict.fromkeys(cards.deck()))),
                              ("Fresh",auto.fresh(),fresh())]:
        pos={(p,l,j):(x+10,y+7) for k,p,l,j,w,x,y in orig}
        group=[]
        for i,(k,p,l,j,w,x,y) in enumerate(sample,1):
            a,b=pos[p,l,j]
            outside=int(abs(x-a)>19 or abs(y-b)>7)
            close=int(max(abs(x-a),abs(y-b))<=5)
            group.append([label,i,k,l,j,w,a,b,x,y,x-a,y-b,outside,close])
        print(label,np.sum([r[-2:] for r in group],axis=0),np.median([r[-4:-2] for r in group],axis=0))
        data=auto.measure(sample,True)
        for j in (0,1):
            v=np.array([pair["a"][j]-pair["o"][j] for pair in data.values() if None not in (pair["a"][j],pair["o"][j])])
            mixed=rng.choice([-1,1],size=(20000,len(v)))@v
            print(j,len(v),sum(v>0),v.mean(),sum(mixed>=v.sum()-1e-9),sum(abs(mixed)>=abs(v.sum())-1e-9))
            for row in group:
                val=data[row[2]][row[5][1]][j]
                row.append("-" if val is None else round(float(val),6))
        rows.extend(group)
    with (grid.ROOT/"meaning/labels-centers.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sample card pair line n word autoX autoY x y dx dy out close first wide".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
