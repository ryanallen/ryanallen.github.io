"""Count single typed letters at the end of the same plant lines.

    python tools/end-alone.py sources/corpora SCRATCH
"""
from collections import Counter
import csv
import grid
import importlib
from pathlib import Path
from statistics import median
import sys

columns=importlib.import_module("maker-columns")
fresh=columns.fresh
jp=columns.jp


def index(source,pages):
    out={}
    for r in source:
        if r["page"] in pages and r["unit"]=="P" and not r["sequence"]:
            words=[grid.words_of(r["body"],mode) for mode in (False,True)]
            if all(words):
                loc=r["locus"]
                assert loc not in out
                out[loc]=(words[0][-1],words[1][-1],r["end"])
    return out


def materials():
    source=list(grid.read_voynich())
    groups={h:set(list(columns.plants(source,h))[:68]) for h in "12"}
    pages=set.union(*groups.values())
    base=index(source,pages)
    copies={name:index(jp.readers.read(path,pages),pages)
            for name,path in (("IT","IT2a-n.txt"),("RF","RF1b-e.txt"))}
    return groups,{"ZL":base,**copies}


def single(w):
    return len(w)==1 and w.isalpha()


def report(tag,h,mode,locs,values,base):
    hits=Counter(w for w in values.values() if single(w))
    ends=[l for l in locs if base[l][2]]
    n=sum(single(values.get(l,"")) for l in ends)
    return [tag,h,mode,len(locs),len(ends),n,sum(hits.values())-n,sum(hits.values()),hits["s"],hits["r"],
            " ".join(k+" "+str(hits[k]) for k in sorted(hits)) or "-"]


def keys(h,pages,base):
    return sorted(l for l in base if l.partition(".")[0] in pages[h])


def main():
    folder=Path(sys.argv[2])
    groups,copies=materials()
    base=copies["ZL"]
    rows=[]
    shared=set.intersection(*(set(v) for v in copies.values()))
    for h in "12":
        locs=keys(h,groups,base)
        fixed=[l for l in locs if l in shared]
        for label,ls in (("All ZL",locs),("Same lines",fixed)):
            for tag,data in copies.items():
                if tag!="ZL" and label=="All ZL":
                    continue
                for i,name in enumerate(("Join","Split")):
                    row=report(tag,h,label+" "+name,ls,{l:data[l][i] for l in ls},base)
                    rows.append(row)
                    print(*row)
            if label=="Same lines":
                for mode,sides in [("Agree joined",[0]),("Agree split",[1]),("Agree both",[0,1])]:
                    keep={l:base[l][sides[0]] for l in ls if len({data[l][i] for data in copies.values() for i in sides})==1}
                    row=report("All three",h,mode,ls,keep,base)
                    rows.append(row)
                    print(*row)
        assert all(w.isalpha() for l in locs if len(w:=base[l][0])==1)
    for seed in fresh.seeds:
        book=index(jp.both.made(fresh.book(folder,seed)),set.union(*groups.values()))
        assert set(book)==set(base),(len(book),len(base),list(set(base)-book.keys())[:4])
        for h in "12":
            locs=keys(h,groups,base)
            for label,ls in (("All ZL",locs),("Same lines",[l for l in locs if l in shared])):
                rows.append(report(seed,h,label,ls,{l:book[l][0] for l in ls},base))
    for r in rows[:22]:
        if r[0]=="ZL" or r[2]=="Agree both":
            part=[t for t in rows[22:] if t[1]==r[1] and t[2]==("All ZL" if r[2].startswith("All") else "Same lines")]
            print(r[:3],[(median(t[i] for t in part),sum(t[i]>=r[i] for t in part)) for i in (7,8,9)])
    with (grid.ROOT/"meaning/end-alone.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book hand mode lines ends close inside total s r letters".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
