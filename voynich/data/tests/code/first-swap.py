"""Count expected exclusive openings with the initial signs and line type fixed.

    python tools/first-swap.py sources/corpora SCRATCH
"""
from collections import defaultdict,Counter
import csv
import importlib
from functools import lru_cache
from math import comb,prod
from pathlib import Path
import sys
import grid
books=importlib.import_module("first-books")
nb=books.nb
hands={r["page"]:r["hand"] for r in grid.read_tsv(grid.HOLDOUT) if r["page"] in nb.pages}


@lru_cache(None)
def spell(w):
    return nb.signs({"body":w})


def sources(folder):
    for tag,data in nb.corpora():
        raw=list(data)
        for split in (False,True):
            yield tag,"Split" if split else "Join",nb.read(raw,split)
    for j,r in enumerate(grid.read_tsv(grid.ROOT/"meaning/whole-books.tsv")):
        if j%4 in (0,3):
            path=folder/f"overlap-{r['seed']}-{j%4}.txt"
            yield r["writer"],r["seed"],nb.read(books.fake(path),False)


def prepare(by,freq):
    where=defaultdict(set)
    first=Counter()
    data=[]
    for p,lines in by.items():
        for loc,start,words in lines:
            for i,w in enumerate(words):
                if nb.clean(w):
                    where[w].add(p)
                    first[w]+=i==0
                    data.append((p,start,i==0,w))
    use={w for w,k in where.items() if len(spell(w))>=7 and len(k)>=2 and 3<=freq[w]<=5}
    seen={w for w in use if first[w]==freq[w]}
    return data,use,seen,where


def group(p,start,w,mode,n):
    letters=spell(w)
    return (p if mode.startswith("Page") else hands[p],start,len(letters),letters[:n])


def predict(data,use,mode,n):
    cells=defaultdict(lambda:[0,0])
    how=defaultdict(Counter)
    freq=Counter(w for p,start,first,w in data) if mode.endswith("uses") else None
    for p,start,first,w in data:
        if len(spell(w))<7:
            continue
        k=group(p,start,w,mode,n)
        if freq:
            k+=freq[w],
        cells[k][0]+=1
        cells[k][1]+=first
        if w in use:
            how[w][k]+=1
    # For each spelling, all its positions must land in opening slots.
    return {w:prod(comb(cells[k][1],n)/comb(cells[k][0],n)
                   for k,n in counts.items()) for w,counts in how.items()}


def main():
    rows=[]
    scores=grid.read_tsv(grid.ROOT/"meaning/first-books.tsv")
    for i,(tag,name,(by,freq)) in enumerate(sources(Path(sys.argv[2]))):
        data,use,seen,where=prepare(by,freq)
        assert (len(use),len(seen))==tuple(int(scores[i][s]) for s in ["long","first"])
        for mode in ("Hand","Page","Hand and uses","Page and uses"):
            for n in (0,1,2):
                prob=predict(data,use,mode,n)
                sure={w for w,v in prob.items() if v==1}
                assert sure<=seen and set(prob)==use
                rows.append([tag,name,mode,n,len(use),len(seen),len(sure),round(sum(prob.values()),5),
                             round(len(seen)-sum(prob.values()),5)])
                if i==0 and n==1:
                    print(mode,sorted((w,round(prob[w],3)) for w in seen))
    for r in rows[:12]:
        fake=[v[-1] for v in rows[72:] if v[2:4]==r[2:4]]
        assert len(fake)==48
        print(r,min(fake),max(fake),sum(v>=r[-1] for v in fake))
    with (grid.ROOT/"meaning/first-swap.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text variant group keep words first certain expected excess".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
