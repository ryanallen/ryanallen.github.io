"""Place stretches of German prose and verse in the same plant layouts."""
import csv
import importlib
import sys
from itertools import islice

import grid
import numpy as np
import texts_all

pair = importlib.import_module("pair-order")


def assess(name, kind, seed, w):
    repeat, _, _, _, _, hits, expected, _, high, *_ = pair.score(w, seed)
    return [kind,name,seed,len(w),len(set(w.values())),repeat,hits,expected,hits-expected,high]


def rows():
    t, real, starts = pair.long.layout()
    _, w, _ = pair.warm.subset(t,"Plants",real,starts)
    assert len({k[0] for k in w})==78
    assert sum((p,l,i+1) in w for p,l,i in w)==4970
    yield assess("Plants","Book",546,w)
    for index,(name, pages) in enumerate(sorted(texts_all.rem(sys.argv[1]).items())):
        stream = (x for page in pages for line in page for x in line)
        v = list(islice(stream,len(w)))
        if len(v)!=len(w):
            continue
        kind = {"P":"Prose","V":"Verse"}[name[0]]
        yield assess(" ".join(name[2:].split()),kind,548000+index,dict(zip(w,v,strict=True)))


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/pair-german.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("kind name seed words types repeat hits expected excess high".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print(data[0])
    for group in ("Prose","Verse"):
        sample = [r for r in data if r[0]==group]
        if not sample:
            print(group,"no samples")
            continue
        v = np.array([r[3:] for r in sample])
        print(group,len(v), np.median(v,axis=0), (v[:,-2]<=data[0][-2]).sum(), (v[:,-1]>=data[0][-1]).sum())
        print("lowest excess", min(sample,key=lambda r:r[-2]))
