"""When do two transcriptions differ only in a tall sign?

    python tools/loop-readings.py sources/corpora
"""
from collections import Counter
import csv
import importlib
from itertools import combinations
import grid

rs=importlib.import_module("rs-endings")
pairs=["tk","pf","tp","tf","kp","kf"]


def read(raw):
    return {r["locus"]:grid.words_of(r["body"],False) for r in raw
            if r["page"] in rs.readers.t.DEV and r["unit"]=="P" and not r["sequence"]}


def compare(one,other):
    for key,a in one.items():
        if key not in other or len(a)!=len(other[key]):
            continue
        b=other[key]
        for i,(x,y) in enumerate(zip(a,b)):
            if len(x)!=len(y) or not x.isalpha() or not y.isalpha() or len(x)<2:
                continue
            strict=all(a[k]==b[k] for k in (i-1,i+1) if 0<=k<len(a))
            for j,(u,v) in enumerate(zip(x,y)):
                if u in "tkpf" and v in "tkpf" and x[:j]==y[:j] and x[j+1:]==y[j+1:]:
                    yield key,i+1,j+1,x,y,strict,u,v


def main():
    keys=rs.readers.t.DEV
    copies=[("ZL",read(grid.read_voynich())),("IT",read(rs.readers.read("IT2a-n.txt",keys))),
            ("RF",read(rs.readers.read("RF1b-e.txt",keys)))]
    rows=[]
    for (name,one),(alt,other) in combinations(copies,2):
        tests=list(compare(one,other))
        for strict in (False,True):
            sites=[t for t in tests if t[5] or not strict]
            for pair in pairs:
                group=[t for t in sites if t[-1] in pair and t[-2] in pair]
                forward=[t for t in group if t[-2]+t[-1]==pair]
                reverse=[t for t in group if t[-1]+t[-2]==pair]
                diff=forward+reverse
                n=len(group)
                locs=" ".join(t[0]+"/"+str(t[1]) for t in diff)
                rows.append([name,alt,"Agree" if strict else "Any",pair,n,len(forward),len(reverse),
                             len(diff),round(100*len(diff)/n,3) if n else "None",locs or "None"])
                print(*rows[-1][:-1])
                if not strict and pair=="tk":
                    print("Check",[t for t in diff if t[0]=="f89r1.20"])
    with (grid.ROOT/"meaning/loop-readings.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("left right neighbors pair places forward reverse count percent examples".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
