"""Compare seven-entry stretches in three copies at the same locations.

    python tools/labels-positions.py sources/corpora
"""
from collections import Counter
import csv
import grid
import importlib
import re

short=importlib.import_module("labels-short")


def nearby(entries):
    words=[(i,j,w) for i,e in enumerate(entries) for j,w in enumerate(e)]
    return {(a,b) for a,b in zip(words,words[1:]) if short.distance(a[2],b[2])<=1}


def main():
    targets=[(r["page"],int(r["start"])) for r in grid.read_tsv(grid.ROOT/"meaning/labels-choice.tsv")]
    pages={p for p,i in targets}
    assert len(targets)==25 and pages<=short.readers.t.WORKING_PAGES
    baseline={}
    rows=[]
    for name,path in [("ZL",None),("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        data=short.readers.read(path,pages) if path else grid.read_voynich()
        labels={}
        for r in data:
            if r["page"] in pages and r["unit"]=="L" and not r["sequence"]:
                assert r["locus"] not in labels
                labels[r["locus"]]=grid.words_of(r["body"],False)
        for p,i in targets:
            raw=[labels.get(f"{p}.{k}",[]) for k in range(i,i+7)]
            text=" / ".join(" ".join(e) or "Missing" for e in raw)
            good=all(e and all(re.fullmatch(r"(?:[a-z]|@\d{3})+",w) for w in e) for e in raw)
            entries=tuple(tuple(tuple(grid.eva_signs(w)) for w in e) for e in raw)
            row=[p,i,name,text]
            if name=="ZL":
                assert good
                baseline[p,i]=entries
            ref=baseline[p,i]
            if not good:
                rows.append(row+["-"]*8)
                continue
            pairs=nearby(entries)
            _,inside,across,total,avg,high=short.compare(entries,1)
            assert len(pairs)==total
            rows.append(row+[sum(map(len,entries)),int(entries==ref),
                             int(list(map(len,ref))==list(map(len,entries))),
                             total,across,len(pairs & nearby(ref)),avg,high])
        group=[r for r in rows if r[2]==name and r[4]!="-"]
        print(name,len(group),Counter(r[4] for r in group),[sum(r[j] for r in group) for j in range(5,10)])
        for r in group:
            if r[7]>=3 or r[:2]==["f70v2",5]:
                print(*r)
    with (grid.ROOT/"meaning/labels-positions.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page start copy entries words same sizes close between keep avg high".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
