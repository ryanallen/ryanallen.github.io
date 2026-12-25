"""Vary the minimum frequency without changing the two-page rule.

    python tools/first-minimum.py sources/corpora SCRATCH
"""
from collections import Counter
import csv
import importlib
from pathlib import Path
import sys
import grid

swap=importlib.import_module("first-swap")


def main():
    rows=[]
    for tag,name,(by,freq) in swap.sources(Path(sys.argv[2])):
        data,_,_,places=swap.prepare(by,freq)
        inside=Counter(w for p,start,first,w in data if not first)
        for low in range(2,6):
            use=[w for w in places if low<=freq[w]<=5 and len(places[w])>=2 and len(swap.spell(w))>=7]
            seen=sorted(w for w in use if not inside[w])
            share=round(100*len(seen)/len(use),3) if use else "None"
            rows.append([tag,name,low,len(use),len(seen),share,", ".join(seen) or "None"])
    for r in rows[:24]:
        f=[v for v in rows[24:] if v[2]==r[2] and v[3]]
        print(*r[:-1],len(f),sum(v[4]*r[3]>=r[4]*v[3] for v in f))
    for low in range(2,6):
        words=[set(r[-1].split(", "))-{"None"} for r in rows[:24] if r[2]==low]
        print(low,sorted(set.intersection(*words)))
    with (grid.ROOT/"meaning/first-minimum.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text version low eligible first percent spellings".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
