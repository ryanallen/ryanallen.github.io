"""Do individual fake pages show the same range of changes in the right edge?

    python tools/room-order.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

stretch=importlib.import_module("room-stretch")


def measure(y):
    split,slope=y.transpose(1,0,2)
    return np.array([(slope-split).mean(axis=0),
                     split.std(axis=0,ddof=1),slope.std(axis=0,ddof=1),
                     ((split>=.8)&(slope>=.8)).sum(axis=0)])


def main():
    data=stretch.away.sample()
    rows=[]
    old=list(grid.read_tsv(grid.ROOT/"meaning/room-ranks.tsv"))
    for name in ("Agreed","All"):
        sets=stretch.opt.borrow.supply(name)
        for mode,choices in [("Slope",[2,3,4]),("Break",[4]),("Fixed",[2])]:
            cases=[list(stretch.pages(data,sets,mode,trial*100)) for trial in range(6)]
            for pct in choices:
                vals=[]
                for trial,case in enumerate(cases):
                    x,y,_=stretch.adjust(case,pct)
                    prior=next(r for r in old if (r["pool"],r["mode"],int(r["pct"]),int(r["trial"]))==(name,mode,pct,trial))
                    assert stretch.tilt.summary(name,mode,x,y)[10]==int(prior["seven"])
                    vals.append(measure(y))
                for j,label in enumerate(["Slope less split","Split spread","Slope spread","Both high"]):
                    v=np.array(vals)[:,j,:]
                    book=v[0,0]
                    assert np.allclose(v[:,0],book)
                    if label=="Both high":
                        assert book==2
                    draws=v[:,1:]
                    below=(draws<book-1e-10).sum(axis=1)
                    above=(draws>book+1e-10).sum(axis=1)
                    same=draws.size-below.sum()-above.sum()
                    quant=np.quantile(draws,[.025,.5,.975])
                    row=[name,mode,pct,label,book,*quant,draws.size,below.sum(),same,above.sum(),
                         below.min(),below.max(),above.min(),above.max()]
                    rows.append([round(float(n),6) if isinstance(n,float) else n for n in row])
                    print(*rows[-1][:5],rows[-1][6],*rows[-1][9:12])
    with (grid.ROOT/"meaning/room-order.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool mode pct test book low middle high sets below tied above bmin bmax amin amax".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
