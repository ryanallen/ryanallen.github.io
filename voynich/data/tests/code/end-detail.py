"""Show each short ending, with examples of spacing and letter changes in fakes.

    python tools/end-detail.py sources/corpora SCRATCH
"""
import csv
from collections import Counter
import grid
import importlib
from pathlib import Path
import random
import sys

end=importlib.import_module("end-alone")


def verdict(words):
    if any(not w[-1].isalpha() for w in words):
        return "Check code"
    if len(set(words))==1:
        return "Same"
    if len({w[-1] for w in words})==1:
        return "Same last letter"
    return "Different last letter"


def manuscript(groups,copies):
    rows=[]
    for h in "12":
        for loc in end.keys(h,groups,copies["ZL"]):
            forms=[word for c in copies.values() for word in c[loc][:2]]
            if any(map(end.single,forms)):
                rows.append(["Plant",h,loc,*forms,verdict(forms)])
    return rows


def control(folder,groups,seed,n):
    book=end.index(end.jp.both.made(end.fresh.book(folder,seed)),set.union(*groups.values()))
    rng=random.Random(seed+303)
    lines=[l for l in sorted(book) if len(book[l][0])>=2 and book[l][0].isalpha()]
    selected=[]
    for letters in ("rs","gm","gm"):
        loc=rng.choice([l for l in lines if l not in selected and book[l][0][-1] in letters])
        selected.append(loc)
    selected+=rng.sample([l for l in lines if l not in selected],n-len(selected))
    for j,l in enumerate(selected):
        w=book[l][0]
        h=end.jp.both.meta[l.partition(".")[0]][0]
        split=w[-1]
        changed=split.translate(str.maketrans("rsgm","srmg")) if j<3 else split
        yield [seed,h,l,w,w,split,split,changed,changed,verdict([w,split,changed])]


def main():
    groups,copies=end.materials()
    rows=manuscript(groups,copies)
    print(len(rows),Counter(r[-1] for r in rows))
    for r in rows:
        if r[-1] not in ("Same","Same last letter"):
            print(*r)
    n=sum(r[-1]!="Same" for r in rows)
    for seed in end.fresh.seeds:
        extra=list(control(Path(sys.argv[2]),groups,seed,n))
        assert Counter(r[-1] for r in extra)=={"Same last letter":n-3,"Different last letter":3}
        rows.extend(extra)
    with (grid.ROOT/"meaning/end-detail.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text hand line zl zls it its rf rfs decision".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
