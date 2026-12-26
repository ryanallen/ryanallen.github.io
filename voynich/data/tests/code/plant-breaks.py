"""Check tiny words before marked picture breaks on working plant pages."""
from collections import Counter
import csv
import importlib
import re

import grid

size = importlib.import_module("plant-size")
readers = importlib.import_module("labels-readers")


def marks(t,w):
    pages = {p[0] for p in t["pages"]}
    assert pages and len(pages)==len(t["pages"]) and pages<=readers.t.DEV
    rows = {}
    for page in sorted(pages):
        for line in (grid.TEXT/(page+".txt")).read_text(encoding="utf8").splitlines():
            match = re.match(r"<([^,>]+),[^>]+>\s*(.*)",line)
            if not match:
                continue
            locus,raw = match.groups()
            if "<->" not in raw:
                continue
            whole = grid.words_of(grid.clean(raw),False)
            pieces = [grid.words_of(grid.clean(part),False) for part in raw.split("<->")]
            assert whole==sum(pieces,[])
            breaks = sorted({sum(len(s) for s in pieces[:j]) for j in range(1,len(pieces))}-{0,len(whole)})
            if breaks:
                assert (page,locus) not in rows
                rows[page,locus] = (whole,breaks)
    out = {}
    for p,lines in zip(t["pages"],t["lines"],strict=True):
        for n,_,_,_,locus in lines:
            key = p[0],locus
            if key in rows:
                whole,breaks = rows[key]
                assert len(whole)==n
                for i,v in enumerate(whole):
                    if (*key,i) in w:
                        assert w[(*key,i)]==v
                out[key] = breaks
    return out


def rows():
    warm = size.warm
    t,w,s = warm.long.layout()
    t,w,s = warm.subset(t,"Plants",w,s)
    pages = {p[0] for p in t["pages"][2:]}
    assert len(pages)==78 and pages<=readers.t.DEV
    breaks = marks(t,w)
    pos,_ = size.places(t,w,s)
    keys = list(w)
    mid = [keys[i] for i in pos["Middle"]]
    near = [k for k in mid if k[2]+1 in breaks.get(k[:2],[])]
    left = Counter(w[k] for k in near)
    hits = {k[:2] for k in mid if w[k]=="sy"}
    assert len(hits)==10
    print(len(mid),len(near),sum(len(v) for k,v in breaks.items() if k[0] in pages))
    for tag,name in [("ZL",None),("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        src = grid.read_voynich() if name is None else readers.read(name,pages)
        text = {(r["page"],r["locus"]):r["body"] for r in src
                if r["page"] in pages and r["unit"]=="P" and not r["sequence"]}
        assert len(text)==997
        for split in [False,True]:
            found = {k for k,v in text.items() if "sy" in grid.words_of(v,split)[1:-1]}
            print(tag,split,len(found),sorted(hits-found),sorted(found-hits))
    counts = Counter(w[k] for k in mid)
    group = [x for x in counts if warm.long.unused.shape(x)[1]==2 and
             (x.endswith("y") or warm.long.unused.shape(x)[0]=="s")]
    for x in sorted(group):
        cases = [k for k in mid if w[k]==x]
        yield [x,len(cases),left[x],len(cases)-left[x],
               sum(k[2] in breaks.get(k[:2],[]) for k in cases if k in near),
               len({k[0] for k in cases})]


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-breaks.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("word total near other between pages".split())
        for row in data:
            print(*row)
            wr.writerow(row)
