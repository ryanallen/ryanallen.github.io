"""Check how often a shuffled page gives as little alternating repetition."""
from collections import defaultdict
import csv
import importlib
from itertools import islice
import sys

import numpy as np
import grid
import texts_all

alt = importlib.import_module("pair-alternate")


def measure(keys, name, rule, words, keep, seed):
    alt.rng = np.random.default_rng(seed)
    draws = 1000 if name=="Book" else 100
    peak = np.zeros(draws+1,dtype=int)
    hits = peak.copy()
    spots = pages = readable = 0
    for places in keys:
        ws = [words[k] if k in keep else None for k in places]
        readable += sum(w is not None for w in ws)
        used,n,p = alt.scan(ws,draws,1)
        spots += n
        pages += used
        peak = np.maximum(peak,p)
        hits += p>=4
    return [name,rule,seed,readable,pages,spots,peak[0],hits[0],draws,
            (peak[1:]<=peak[0]).sum(),(hits[1:]<=hits[0]).sum(),hits[1:].mean()]


def rows():
    books = dict(alt.once.books())
    positions = {name:dict(alt.once.positions(b)) for name,b in books.items()}
    keep = set.intersection(*(set(x) for x in positions.values()))
    template = defaultdict(list)
    for (p,l),(_,ws) in books["Book"].items():
        template[p].extend((p,l,i) for i in range(len(ws)))
    _,w,_ = alt.plant_layout()
    pages = {k[0] for k in w}
    plant = [template[p] for p in template if p in pages]
    common = set(w)&keep
    assert len(common)==5935
    for j,(name,pos) in enumerate(positions.items()):
        yield measure(template.values(),name,"Working",pos,keep,553000+j)
        yield measure(plant,name,"Plants",pos,common,553100+j)
    for i,(name,v) in enumerate(sorted(texts_all.rem(sys.argv[1]).items())):
        it = (x for p in v for line in p for x in line)
        words = list(islice(it,len(w)))
        if len(words)==len(w):
            yield measure(plant," ".join(name[2:].split()),"German",dict(zip(w,words,strict=True)),common,553200+i)


if __name__=="__main__":
    data=list(rows())
    with (grid.ROOT/"meaning/pair-low.tsv").open("w",encoding="utf8",newline="") as out:
        wr = csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("name kind seed words pages places peak hits draws low fewer average".split())
        wr.writerows(data)
    print(data[:2])
    for kind in ("Working","Plants","German"):
        sample = [r for r in data if r[1]==kind and r[0]!="Book"]
        print(kind,len(sample),np.median(np.array([r[6:] for r in sample]),axis=0),
              sum(r[6]<=data[int(kind!="Working")][6] for r in sample),
              sum(r[7]<=data[int(kind!="Working")][7] for r in sample))
