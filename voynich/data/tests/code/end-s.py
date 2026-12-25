"""Change one choice at a time on the same five offers from the writer.

    python tools/end-s.py sources/corpora SCRATCH

Use the records of end-weight.py. Later output remains fixed.
"""
from collections import Counter
import csv
import grid
import json
from pathlib import Path
import sys


def intervals(choices,rule):
    weight=[v[1]*(2 if rule(v[0]) else 1) for v in choices]
    total=sum(weight)
    a=0
    for v,x in zip(choices,weight):
        yield v[0],a/total,(a+x)/total
        a+=x


def measure(records,rule):
    c=Counter()
    for choices in records:
        old=list(intervals(choices,lambda w:False))
        new=list(intervals(choices,rule))
        for w,a,b in new:
            if len(w)==1:
                c["one"]+=b-a
                c[w]+=b-a
            c["offer"]+=rule(w)
            for v,x,y in old:
                mass=max(0,min(y,b)-max(x,a))
                if w!=v:
                    c["move"]+=mass
                    if w=="s" and len(v)==1:
                        c["other"]+=mass
    return [round(c[key],5) for key in ("offer","one","s","r","move","other")]


def first(folder):
    locations={r["locus"] for r in grid.read_voynich() if r["hand"]=="1" and r["section"]=="H"
               and r["unit"]=="P" and not r["end"] and not r["sequence"] and grid.words_of(r["body"],False)}
    for seed in range(18400,18412):
        data=json.loads((folder/f"end-weight-{seed}.txt.json").read_text(encoding="utf8"))
        proposals=[c for p,l,end,c,b,a in data if c and l.partition(",")[0] in locations]
        yield seed,proposals


def main():
    books=list(first(Path(sys.argv[2])))
    counts=Counter(v[0] for s,book in books for choices in book for v in choices)
    other=min((w for w in counts if len(w)>1),key=lambda w:(abs(counts[w]-counts["s"]),w))
    print("Compared",counts["s"],other,counts[other])
    prev={int(r["book"]):r for r in grid.read_tsv(grid.ROOT/"meaning/end-weight.tsv")
          if r["pages"]=="Plants 1" and r["kind"]=="Continues"}
    rows=[]
    for label,rule in [("Usual",lambda w:False),("All singles",lambda w:len(w)==1),
                       ("Just s",lambda w:w=="s"),("Just "+other,lambda w:w==other)]:
        group=[]
        for seed,book in books:
            r=[seed,label,len(book),*measure(book,rule)]
            assert len(book)==int(prev[seed]["invent"])
            if label in ("Usual","All singles"):
                assert abs(r[4]-float(prev[seed]["usual" if label=="Usual" else "double"]))<.00002
            group.append(r)
        print(label,[round(sum(col),4) for col in zip(*(r[2:] for r in group))])
        rows.extend(group)
    with (grid.ROOT/"meaning/end-s.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book rule lines offered singles s r changed other".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
