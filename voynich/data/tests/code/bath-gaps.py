"""Put gaps back into the bath writer without changing its layout or seed."""
from concurrent.futures import ThreadPoolExecutor
import csv
import grid
import importlib
import numpy as np

bath=importlib.import_module("bath-inside")
other=importlib.import_module("writer-other")


def pairs():
    settings=dict(bath.fav.tables())["Baths"]
    old=other.layouts(bath.keys)
    restored=dict(settings,lines=[old[p[0]] for p in settings["pages"]])
    gaps=0
    for a,b in zip(restored["lines"],settings["lines"]):
        assert len(a)==len(b)
        for x,y in zip(a,b):
            assert x[:3]==y[:3] and x[-1].partition(",")[0]==y[-1]
            gaps+=len(x[3])
    assert gaps==54
    jobs=[(t,seed,rule) for seed in [*range(1000,1016),*range(51300,51320)]
          for t,rule in [(settings,"Closed"),(restored,"Gaps")]]
    with ThreadPoolExecutor(3) as pool:
        for (_,seed,rule),v in zip(jobs,pool.map(bath.make,jobs)):
            yield ["Original" if seed<2000 else "Fresh",seed,rule,*v,v.mean()]


if __name__=="__main__":
    data=list(pairs())
    with (grid.ROOT/"meaning/bath-gaps.tsv").open("w",encoding="utf8",newline="") as out:
        w=csv.writer(out,delimiter="\t",lineterminator="\n")
        w.writerow("batch seed rule first second third fourth lead".split())
        for row in data:
            w.writerow(row[:3]+[round(float(x),6) for x in row[3:]])
    for name in ["Original","Fresh"]:
        v=np.array([row[3:] for row in data if row[0]==name]).reshape(-1,2,5)
        d=v[:,1]-v[:,0]
        print(name,v.mean(axis=0).round(3),(d>0).sum(axis=0),flush=True)
