"""Look up the same spellings away from the page in the three typed copies.

    python tools/whole-counts.py sources/corpora
"""
from collections import Counter
import csv
import importlib
import grid

ink=importlib.import_module("whole-ink")
readers=importlib.import_module("labels-readers")


def sample(lines):
    loci={}
    counts=Counter()
    for r in lines:
        if r["page"] not in ink.keys or r["unit"]!="P" or r["sequence"]:
            continue
        loci[r["locus"]]=r
        counts.update((r["page"],w) for w in grid.words_of(r["body"],False))
    return loci,counts


def main():
    copies=[sample(grid.read_voynich()),*[sample(readers.read(f,set(ink.keys)))
                                         for f in ("IT2a-n.txt","RF1b-e.txt")]]
    rows=[]
    for gap,p,a,c,u,v,w in ink.cases(range(1,6)):
        if " " in w:
            continue
        style=ink.keys[p]
        row=[style,gap,a,c,w]
        for lines,count in copies:
            same=a in lines and c in lines and any(t[-1]==w for t in ink.q.compare(lines[a],lines[c]))
            common=sum(count[k,w] for k in ink.keys if k!=p and ink.keys[k]==style)
            rest=sum(count[k,w] for k in ink.keys if ink.keys[k]!=style)
            row.extend(["Yes" if same else "No",common,rest])
        rows.append(row)
    for r in rows:
        if r[1]==1 or r[6]==0:
            print(*r)
    for d in [True,False]:
        for s in "AB":
            part=[r for r in rows if (r[1]==1)==d and r[0]==s]
            print(s,d,len(part),Counter(sum(r[6]>=i for i in [1,5,20]) for r in part))
    with (grid.ROOT/"meaning/whole-counts.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("style gap top bottom word zl here other it here2 other2 rf here3 other3".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
