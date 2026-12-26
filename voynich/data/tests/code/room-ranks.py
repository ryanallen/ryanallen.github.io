"""Where does the book land among fake sets when either direction can miss?

    python tools/room-ranks.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

stretch=importlib.import_module("room-stretch")


def compare(x,y):
    scores=np.vstack((stretch.away.near.combine(x),y.mean(axis=0)))
    assert scores.shape==(7,501)
    ranks=[]
    for score in scores:
        _,ix,n=np.unique(np.round(score,10),return_inverse=True,return_counts=True)
        ranks.append(((np.cumsum(n)-(n+1)/2)[ix])/5)
    ranks=np.array(ranks)
    dist=abs(ranks-50).max(axis=0)
    far=(dist[1:]>=dist[0]-1e-9).sum()
    winner=", ".join(np.array(["Spread","Strip","Space","Last","First","Split","Slope"])[
        np.isclose(abs(ranks[:,0]-50),dist[0])])
    return [*ranks[:,0],winner,dist[0],far,*np.median(scores[:,1:],axis=1)]


def main():
    data=stretch.away.sample()
    rows=[]
    old=list(grid.read_tsv(grid.ROOT/"meaning/room-stretch.tsv"))
    for name in ("Agreed","All"):
        sets=stretch.opt.borrow.supply(name)
        for mode,choices in [("Slope",[2,3,4]),("Break",[4]),("Fixed",[2])]:
            cases={}
            for trial in range(6):
                cases[trial]=list(stretch.pages(data,sets,mode,trial*100))
            for pct in choices:
                collected=[]
                for trial,case in cases.items():
                    x,y,_=stretch.adjust(case,pct)
                    seven=stretch.tilt.summary(name,mode,x,y)[10]
                    if trial==0:
                        prior=next(r for r in old if (r["pool"],r["mode"],int(r["pct"]))==(name,mode,pct))
                        assert seven==int(prior["seven"])
                    row=[name,mode,pct,trial,seven,*compare(x,y)]
                    collected.append(row[14])
                    rows.append([round(float(v),5) if isinstance(v,float) else v for v in row])
                print(*rows[-6][:14],collected,flush=True)
    with (grid.ROOT/"meaning/room-ranks.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool mode pct trial seven spread strip space last first split slope which away far s t g l r a b".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
