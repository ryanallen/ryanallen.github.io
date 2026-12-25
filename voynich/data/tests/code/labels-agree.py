"""Is the spelling of a matched label more stable than expected?

    python tools/labels-agree.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import importlib
from math import comb,prod
import grid

readers = importlib.import_module("labels-readers")
near = readers.near


def matched(groups,body,tags,known,condition):
    outside = Counter(w for ws in body.values() for w in set(ws))
    pools = defaultdict(list)
    for pages in groups.values():
        for p in pages:
            own = set(body[p])
            for w in sorted(tags[p]):
                freq = outside[w]-int(w in own)
                key = [p]
                if condition:
                    key.append((len(w)-4)//2)
                if condition==2:
                    key.append(sum(freq>=x for x in (1,5,20,50)))
                pools[tuple(key)].append((w in own,w in known[p]))
    counts = []
    for values in pools.values():
        n = sum(v[0] for v in values)
        if n:
            counts.append((len(values),n,sum(v[1] for v in values)))
    movable = sum(n for size,n,ok in counts if size>n)
    sensitive = sum(n for size,n,ok in counts if size>n and ok<size)
    all_ok = prod(comb(ok,n) for size,n,ok in counts)
    total = prod(comb(size,n) for size,n,ok in counts)
    return [movable,sensitive,all_ok,total,f"{100*all_ok/total:.4f}"]


def main():
    groups,body,tags = near.sample()
    pages = set(sum(groups.values(),[]))
    original,_ = readers.index(grid.read_voynich())
    other,paragraphs = readers.index(readers.read("IT2a-n.txt",pages))
    known = {p:{w for k,w in original[p].items() if other[p].get(k)==w} for p in pages}
    hits = [(p,w) for p in pages for w in tags[p]&set(body[p])]
    assert len(hits)==17 and all(w in known[p]&paragraphs[p] for p,w in hits)
    rows = [[label,*matched(groups,body,tags,known,i)] for i,label in
            enumerate(("Page","Page and length","Page, length and frequency"))]
    # Score a deal by its matches and by how many fail in the other copy.
    # A base larger than the number of labels keeps those counts separate.
    base = 1+sum(len(tags[p]) for p in pages)
    hist = Counter({0:1})
    for block in groups.values():
        matrix = []
        for p in block:
            entries = []
            for q in block:
                matches = tags[p]&set(body[q])
                lost = matches-(known[p]&paragraphs[q])
                entries.append(len(matches)*base+len(lost))
            matrix.append(entries)
        hist = near.combine(hist,near.exact(matrix))
    same = sum(v for k,v in hist.items() if k//base==len(hits))
    ok = hist[len(hits)*base]
    rows.append(["Whole piles","See note","See note",ok,same,f"{100*ok/same:.4f}"])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/labels-agree.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule movable sensitive agree total percent".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
