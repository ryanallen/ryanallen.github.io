"""Separate variation between books from differences between settings.

    python tools/maker-spread.py sources/corpora SCRATCH

Use the odd books from maker-split.py, one score per book per test.
"""
from concurrent.futures import ProcessPoolExecutor
import csv
import importlib
from pathlib import Path
import re
from statistics import mean,stdev
import sys
from unittest.mock import patch

split=importlib.import_module("maker-split")
d=split.d
grid=split.trial.maker.grid


def original(folder,odd=1):
    use,_=split.trial.maker.working()
    keys=[k for k in use if (86 if k=="fRos" else int(re.match(r"f(\d+)",k)[1]))%2==odd]
    ref={}
    for line in d.MID.T.R:
        if line["page"] in keys:
            ref.setdefault(line["page"],[]).append(line["w"])
    assert set(keys)==set(ref)
    with patch.object(d,"half",return_value=list(ref.values())):
        return d.measure((folder/"working.txt",odd))


def main():
    folder=Path(sys.argv[2]).resolve()
    target=original(folder)
    items=list(grid.read_tsv(grid.ROOT/"meaning/maker-split.tsv"))
    assert len(items)==36 and all(r["leaves"]=="Odd leaves" for r in items)
    jobs=[(split.filename(folder,r["version"],int(r["seed"])),1) for r in items]
    with ProcessPoolExecutor(3) as pool:
        values=list(pool.map(d.measure,jobs))
    names=split.NAMES[:3]
    assert len(d.STEP)==27
    out=[]
    for r,m in zip(items,values):
        assert abs(d.loss(m,target)-float(r["previous"]))<.0000001
        for k,step in d.STEP.items():
            diff=(m[k]-target[k])/step
            out.append([r["seed"],r["version"],k,f"{target[k]:.8f}",f"{m[k]:.8f}",
                        f"{diff:.6f}",f"{min(60,diff**2):.6f}",f"{diff**2:.6f}"])
    stats=[]
    for k,step in d.STEP.items():
        v=[[float(r[5]) for r in out if r[1]==name and r[2]==k] for name in names]
        stats.append([k,*[stdev(t) for t in v],max(map(mean,v))-min(map(mean,v)),
                      *[mean(float(r[i]) for r in out if r[2]==k) for i in [6,7]]])
    print("Widely spread",sorted(stats,key=lambda r:-mean(r[1:4]))[:4])
    print("Shift exceeds average spread",[r[0] for r in stats if r[4]>mean(r[1:4])])
    for name in names:
        a=[r for r in out if r[1]==name]
        print(name,"caps",sum(float(r[7])>60 for r in a),*[mean(float(r[j]) for r in a) for j in [6,7]])
    with (grid.ROOT/"meaning/maker-spread.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("seed setting test target score diff capped open".split())
        w.writerows(out)


if __name__=="__main__":
    main()
