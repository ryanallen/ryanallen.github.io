"""Locate star doubles across readings and remove each contributing page in turn."""
from collections import defaultdict
import csv
import importlib
import itertools

import grid

other = importlib.import_module("plant-other-doubles")
readings = importlib.import_module("plant-readings")
word = "qokeey"


def sources():
    t,w,_ = other.around.warm.long.layout()
    gaps = other.around.check.marks(t,w)
    names = {l:(p[0],p[1]) for p,ls in zip(t["pages"],t["lines"],strict=True) if p[4]=="stars"
             for n,_,_,_,l in ls if (p[0],l) not in gaps}
    for key,space,d in readings.copies(set(names)):
        pages = defaultdict(list)
        sheets = {}
        for l,(p,sheet) in names.items():
            sheets[p] = sheet
            for ok,g in itertools.groupby(enumerate(d.get(l,[])),lambda iw:iw[1].isalpha()):
                if ok:
                    part = list(g)
                    if len(part)>=3:
                        pages[p].append((l,part[0][0]+1,[u for _,u in part]))
        yield key,space,pages,sheets,len(set(names)-set(d))


def rows():
    for key,space,pages,sheets,missing in sources():
        def count(exclude):
            lines = [[a for l,i,a in groups] for p,groups in pages.items() if p!=exclude]
            return other.place.count(lines,word)
        obs,exp,_,_,_,_ = count(None)
        if key=="ZL" and space=="Closed":
            assert (obs,exp)==(10,3.762487)
        for p,parts in sorted(pages.items()):
            sites = [(l,start+i) for l,start,a in parts for i in range(len(a)-1) if a[i:i+2]==[word]*2]
            triples = sum(a[i:i+3]==[word]*3 for l,start,a in parts for i in range(len(a)-2))
            left,expected,low,high,both,_ = count(p)
            assert obs-left==len(sites)
            yield [key,space,missing,p,sheets[p],sum(a.count(word) for l,start,a in parts),
                   len(sites),len({l for l,i in sites}),triples,
                   " ".join(f"{l}/{i}" for l,i in sites) or "-",obs,exp,left,expected,both]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-double-sites.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces missing page sheet copies doubles lines triples sites all expected left mean chance".split())
        wr.writerows(data)
    print(len(data))
    for (k,s),items in itertools.groupby(data,key=lambda r:(r[0],r[1])):
        a = list(items)
        print(k,s,a[0][2],a[0][10:12],sum(r[6]>0 for r in a),len({r[4] for r in a if r[6]}),
              sum(r[7] for r in a),sum(r[8] for r in a),min(r[12]-r[13] for r in a),
              max(r[14] for r in a),[r[9] for r in a if r[6]])
