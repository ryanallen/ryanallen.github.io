"""Move the boundary in the same eight groups and six invented pairs on Osuna 12v.

python tools/osuna-split.py PATH_TO_WDL_7324_PDF
"""
import csv
import importlib
import numpy as np
from pathlib import Path
import sys

pairs=importlib.import_module("osuna-pairs")


def passed(patch,fraction,split):
    low,high=np.percentile(patch,[5,90])
    ink=patch<low+fraction*(high-low)
    heights=[]
    for half in np.hsplit(ink,[split]):
        rows=np.nonzero(half.sum(axis=1)>=2)[0]
        if not len(rows):
            return None
        heights.append(int(rows[-1]-rows[0]+1))
    a,b=heights
    return int(5*b>=6*a)


def rows(path):
    images=list(pairs.pictures(path))
    for cutoff in [35,50,65]:
        for split in range(12,49):
            counts=[0]*6
            for which,label,patch in images:
                result=passed(patch,cutoff/100,split)
                if split==30:
                    assert result==pairs.score(patch,cutoff/100)[-1]
                j=0 if which in ("Left","Right") else 3
                if result is None:
                    counts[j+2]+=1
                elif result:
                    counts[j+int(label not in ("tl","Right tall"))]+=1
            yield [cutoff,split,*counts]


if __name__=="__main__":
    data=list(rows(sys.argv[1]))
    root=Path(__file__).resolve().parents[1]
    with (root/"meaning/osuna-split.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("cut split picked false empty sticks other blank".split())
        wr.writerows(data)
    for cut in (35,50,65):
        group=[r for r in data if r[0]==cut]
        both=[r for r in group if r[2]==2 and not r[4]]
        print(cut,"all clear",sum(r[4]==0 for r in group),"both",len(both),
              "fewest other pairs",min((r[3] for r in both),default=None),
              "no wrong picks",sum(r[3]==0 for r in both),
              "drew correct",sum(r[5:]==[2,0,0] for r in group))
        print("best",sorted(both,key=lambda r:r[3])[:3])
