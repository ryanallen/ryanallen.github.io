"""Compare line openings with the ordinary books of nonsense.

    python tools/first-books.py sources/corpora SCRATCH
"""
from collections import Counter
import csv
import sys
import importlib
from pathlib import Path
import numpy as np
import grid
nb=importlib.import_module("first-neighbors")


def fake(path):
    for row in path.read_text(encoding="utf8").splitlines():
        p=row[1:].partition(".")[0]
        if p in nb.pages:
            yield from grid.read_page(p,row,{})


def measure(tag,version,data,split=False):
    by,f=nb.read(data,split)
    words=[w for w,n in f.items() if 3<=n<=5 and nb.clean(w)]
    starts=Counter(ws[0] for lines in by.values() for _,_,ws in lines)
    pages=Counter(w for lines in by.values() for w in {w for _,_,ws in lines for w in ws})
    subset=[w for w in words if nb.long(w) and pages[w]>=2]
    only=[w for w in words if starts[w]==f[w]]
    few=[w for w in subset if starts[w]==f[w]]
    if tag in ("IT","RF","ZL"):
        print(tag,version,len(words),len(only),len(subset),few)
    # The first column in each trial is the actual ordering.
    trial=nb.run(by,f,False,1,np.random.default_rng(267))
    return [tag,version,len(by),sum(starts.values()),trial[0][1],*trial[-1][:2],
            len(words),len(only),len(subset),len(few)]


def main():
    rows=[]
    for tag,raw in nb.corpora():
        lines=list(raw)
        rows.extend(measure(tag,mode,lines,mode=="Split") for mode in ["Join","Split"])
    folder=Path(sys.argv[2]).resolve()
    books=[("ZL","Join",grid.read_voynich())]
    for j,r in enumerate(grid.read_tsv(grid.ROOT/"meaning/whole-books.tsv")):
        if j%4 not in (0,3):
            continue
        path=folder/f"overlap-{r['seed']}-{j%4}.txt"
        data=list(fake(path))
        books.append((r["writer"],r["seed"],data))
        score=measure(r["writer"],r["seed"],data)
        assert score[2]==rows[0][2],score
        rows.append(score)
    common=set.intersection(*[{r["locus"] for r in data if r["page"] in nb.pages and
                              r["unit"]=="P" and not r["sequence"] and nb.signs(r)}
                               for _,_,data in books])
    subset=[measure(name,version,[r for r in data if r["locus"] in common]) for name,version,data in books]
    assert all(r[3]==len(common) for r in subset)
    for mode,part in [("All",rows),("Shared",subset)]:
        print(mode,part[0])
        for name in ("Usual B","Another usual B"):
            group=[r[4:] for r in part if r[0]==name]
            assert len(group)==24
            print(name,[(min(v),round(sum(v)/24,2),max(v),sum(n>=target for n in v))
                        for target,v in zip(part[0][4:],zip(*group))])
    with (grid.ROOT/"meaning/first-books.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sample text name pages lines alike options adjacent words only long first".split())
        for mode,part in [("All",rows),("Shared",subset)]:
            w.writerows([[mode,*r] for r in part])


if __name__=="__main__":
    main()
