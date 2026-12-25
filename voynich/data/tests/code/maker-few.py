"""Are the extra recurring pairs used just twice or more than twice?

    python tools/maker-few.py sources/corpora SCRATCH

Read the ordinary odd books used by maker-pairs.py.
"""
from collections import Counter
import csv
import importlib
from pathlib import Path
from random import Random
from statistics import mean
import sys

both=importlib.import_module("maker-pairs")
grid=both.grid


def hold(pages,rng):
    for page in pages:
        words=[w for l in page for w in l[1:-1]]
        rng.shuffle(words)
        it=iter(words)
        yield [[v if i==0 or i==len(l)-1 else next(it) for i,v in enumerate(l)] for l in page]


def counts(pages):
    pairs=Counter((a,b) for page in pages for l in page for a,b in zip(l,l[1:]))
    return [sum(x for x in pairs.values() if x==2),sum(x for x in pairs.values() if x>2)]


def main():
    folder=Path(sys.argv[2]).resolve()
    rng=Random(256)
    rows=[]
    for r in grid.read_tsv(grid.ROOT/"meaning/maker-pairs.tsv"):
        if r["name"]!="Usual":
            continue
        seed=int(r["seed"])
        pages=both.spread.d.half(both.spread.split.filename(folder,"Usual",seed),1)
        base=counts(pages)
        assert sum(base)==int(r["total"])
        row=[seed,*base]
        for method in (hold,both.mix):
            score=[counts(method(pages,rng)) for _ in range(20)]
            row.extend(round(mean(col),3) for col in zip(*score))
        rows.append(row)
    print(list(map(mean,zip(*rows))))
    print("Over mixes",[sum(r[i]>r[i+j] for r in rows) for i in (1,2) for j in (2,4)])
    with (grid.ROOT/"meaning/maker-few.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("seed twice more twoheld moreheld twomix moremix".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
