"""Count all four tall initials at paragraph starts, inside lines and at other openings.

    python tools/joins-tall.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import importlib
import grid

readers=importlib.import_module("labels-readers")


def sample():
    pages=defaultdict(list)
    for r in grid.read_voynich():
        if r["unit"]=="P" and not r["sequence"] and r["hand"] in ("1","2","3","4","5"):
            pages[r["page"]].append(r)
    it={r["locus"]:r for r in readers.read("IT2a-n.txt",set(pages)) if r["unit"]=="P" and not r["sequence"]}
    for page,rows in pages.items():
        for a,b in zip(rows,rows[1:]):
            if any(r["locus"] not in it for r in (a,b)):
                continue
            x,y=it[a["locus"]],it[b["locus"]]
            if any(not grid.words_of(r["body"],False) for r in (a,b,x,y)):
                continue
            for name,first,last,words in [("ZL",b,a,b),("IT with ZL breaks",b,a,y),("IT",y,x,y)]:
                yield name,b["section"],b["hand"],first["start"] or last["end"],grid.words_of(words["body"],False)


def main():
    groups=defaultdict(list)
    for name,sec,h,start,words in sample():
        for s,a in [(sec,h),("All","All")]:
            groups[name,s,a,start].append(words)
    out=[]
    for (name,s,h,start),lines in sorted(groups.items()):
        inside=Counter(w[0] for l in lines for w in l[1:])
        heads=Counter(l[0][0] for l in lines)
        for sign in "ktpf":
            expected=sum(sum(w.startswith(sign) for w in l)/len(l) for l in lines)
            row=[name,s,h,"Start" if start else "Continue",sign,len(lines),heads[sign],
                 round(expected,3),sum(inside.values()),inside[sign]]
            out.append(row)
            if s=="All" or (s=="H" and h in "12" and sign=="k"):
                print(*row)
    with (grid.ROOT/"meaning/joins-tall.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy section hand type sign lines actual expected words inside".split())
        w.writerows(out)


if __name__=="__main__":
    main()
