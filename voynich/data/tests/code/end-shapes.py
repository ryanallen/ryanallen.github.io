"""Compare descriptions of unusual shapes in matched locations in three typed copies.

    python tools/end-shapes.py sources/corpora
"""
from collections import Counter
import csv
import grid
import importlib
import random

jp=importlib.import_module("joins-plants")
codes=["@152","@243","@244"]


def collect(source,safe):
    return {r["locus"]:[grid.eva_signs(w) for w in grid.words_of(r["body"],False)] for r in source
            if r["page"] in safe and r["unit"]=="P" and not r["sequence"]}


def compare(tag,other,source,target,code,position):
    total=0
    aligned=Counter()
    elsewhere=Counter()
    pick=random.Random(306)
    for loc,line in source.items():
        second=target.get(loc,[])
        for i,w in enumerate(line):
            if code not in w:
                continue
            kind="Alone" if len(w)==1 else "Last in word" if w[-1]==code else "Elsewhere"
            if kind!=position:
                continue
            total+=1
            if len(line)!=len(second) or len(w)!=len(second[i]):
                continue
            j=w.index(code)
            v=second[i]
            if w[:j]!=v[:j] or w[j+1:]!=v[j+1:]:
                continue
            aligned[v[j]]+=1
            rest=[s for k,row in enumerate(second) for z,s in enumerate(row)
                  if (i,j)!=(k,z) and s.isalpha()]
            if rest:
                elsewhere[pick.choice(rest)]+=1
    def show(c):
        return " ".join(f"{k} {n}" for k,n in c.most_common()) or "-"
    return [tag,other,code,position,total,sum(aligned.values()),show(aligned),
            sum(elsewhere.values()),show(elsewhere)]


def main():
    safe=jp.readers.t.DEV & set(jp.both.meta)
    copies={"ZL":collect(grid.read_voynich(),safe)}
    for name,path in [("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        copies[name]=collect(jp.readers.read(path,safe),safe)
    rows=[]
    for tag in ("RF","ZL"):
        for other in copies:
            if tag==other:
                continue
            for code in codes:
                for pos in ["Alone","Last in word","Elsewhere"]:
                    row=compare(tag,other,copies[tag],copies[other],code,pos)
                    if row[4]:
                        rows.append(row)
                        if tag=="RF" and other=="IT":
                            print(*row)
    with (grid.ROOT/"meaning/end-shapes.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("source target code kind words used same controls different".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
