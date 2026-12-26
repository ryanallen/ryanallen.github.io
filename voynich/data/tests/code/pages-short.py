"""Replay line exchanges with marks, counting each rejected group once.

    python tools/pages-short.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("pages-faces")
watch={"f10v","f11r","f52r","f53r"}


def batches(rng,counts,lengths):
    starts=np.cumsum([0]+counts[:-1])
    need=500
    while need:
        order=rng.permuted(np.tile(np.arange(len(lengths)),(need,1)),axis=1)
        sizes=np.add.reduceat(lengths[order],starts,axis=1)
        yield sizes
        need-=sum((sizes>=50).all(axis=1))


def rows():
    meta,words=src.src.sample()
    lines=defaultdict(list)
    for r in grid.read_voynich():
        if r["page"] in meta and r["unit"]=="P" and not r["sequence"]:
            size=sum(w.isalpha() for w in grid.words_of(r["body"],False))
            if size:
                lines[r["page"]].append(size)
    keys=sorted({meta[ps[0]][:-1] for _,_,ps,_ in src.sample()})
    rng=np.random.default_rng(480)
    for key in keys:
        n=sum(len(words[p]) for p in meta if meta[p][:-1]==key)
        rng.permuted(np.tile(np.arange(n),(500,1)),axis=1)
    total=rescued=0
    for key in keys:
        ps=sorted(p for p in meta if meta[p][:-1]==key)
        counts=[len(lines[p]) for p in ps]
        lengths=np.array([k for p in ps for k in lines[p]])
        data=np.vstack(list(batches(rng,counts,lengths)))
        bad=data<50
        failed=bad.any(axis=1)
        watchmask=np.array([p in watch for p in ps])
        group=" ".join(key)
        only=failed&~bad[:,~watchmask].any(axis=1)
        total+=sum(failed)
        rescued+=sum(only)
        for j,p in enumerate(ps):
            yield [group,p,counts[j],sum(lines[p]),counts[j]*lengths.mean(),
                   len(data),sum(bad[:,j]),sum(failed),sum(only),sum((data[:,j]<35))]
    print(total,rescued)
    assert total==88103


def main():
    with (grid.ROOT/"meaning/pages-short.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group page lines words expected draws short rejected rescued lower".split())
        count=0
        for r in rows():
            vals=[round(float(v),4) if isinstance(v,float) else v for v in r]
            count+=1
            w.writerow(vals)
            if r[8] or r[1] in watch:
                print(*vals)
        print(count)


if __name__=="__main__":
    main()
