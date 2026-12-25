"""Does one common pair of words explain the spread in repeated pairs?

    python tools/maker-pairs.py sources/corpora SCRATCH

Use the odd books scored in maker-spread.py.
"""
from collections import Counter
import csv
import importlib
from pathlib import Path
from random import Random
from statistics import mean,stdev
import sys

spread=importlib.import_module("maker-spread")
grid=spread.grid


def occurrences(pages):
    pairs=Counter((u,v) for page in pages for line in page for u,v in zip(line,line[1:]))
    uses=sorted((n for n in pairs.values() if n>1),reverse=True)
    return [sum(uses),uses[0],sum(uses[1:11])]


def mix(pages,rng):
    for page in pages:
        words=sum(page,[])
        rng.shuffle(words)
        it=iter(words)
        yield [[next(it) for _ in l] for l in page]


def main():
    folder=Path(sys.argv[2]).resolve()
    rng=Random(253)
    rows=[]
    for item in grid.read_tsv(grid.ROOT/"meaning/maker-spread.tsv"):
        if item["test"]!="two":
            continue
        name,n=item["setting"],int(item["seed"])
        pages=spread.d.half(spread.split.filename(folder,name,n),1)
        count,top,ten=occurrences(pages)
        assert count==float(item["score"])
        mixed=[occurrences(mix(pages,rng)) for _ in range(20)]
        rows.append([name,n,count,top,ten,count-top,count-top-ten,
                     *[round(mean(t),3) for t in zip(*mixed)]])
    for name in spread.split.NAMES[:3]:
        v=list(zip(*(r for r in rows if r[0]==name)))
        print(name,"standard deviations",[round(stdev(v[i]),2) for i in [2,5,6,7]],
              "averages",[round(mean(v[i]),2) for i in [2,3,4,7]])
    with (grid.ROOT/"meaning/maker-pairs.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("name seed total largest ten less fewer mixed biggest next".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
