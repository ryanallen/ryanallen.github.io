"""Compare later stretches of Bible translations by vocabulary size."""
import csv
import importlib
from itertools import islice
import sys

import grid
import numpy as np
import texts_all

german = importlib.import_module("pair-german")
pair = german.pair


def rows():
    t, real, starts = pair.long.layout()
    _, w, _ = pair.warm.subset(t,"Plants",real,starts)
    assert len(w)==6001 and len(set(w.values()))==2291
    yield german.assess("Plants","Book",546,w)
    eligible = []
    for name,pages in sorted(texts_all.bible(sys.argv[1]).items()):
        stream = (x for page in pages for line in page for x in line)
        v = list(islice(stream,len(w),2*len(w)))
        if len(v)==len(w):
            eligible.append((abs(len(set(v))-len(set(w.values()))), name, v))
    for j,(_,title,v) in enumerate(sorted(eligible)):
        name = " ".join(title.removeprefix("Bible, ").split())
        group = "Closest ten" if j<10 else "Other"
        yield german.assess(name,group,550000+j,dict(zip(w,v,strict=True)))


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/pair-bible.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("kind name seed words types repeat hits expected excess high".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print(data[0])
    for sample in (data[1:11],data[1:]):
        v = np.array([r[3:] for r in sample])
        print(len(v), np.median(v,axis=0), (v[:,-2]<=data[0][-2]).sum(), (v[:,-1]>=data[0][-1]).sum())
        for f in (min,max):
            print(f(sample,key=lambda r:r[-2]))
