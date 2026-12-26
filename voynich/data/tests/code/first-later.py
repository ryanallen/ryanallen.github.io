"""When a line begins with a repeated word, is this its earliest or latest page?"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import random

first=importlib.import_module("first-unused")
once=first.once


def shuffle(pages):
    bins=defaultdict(list)
    for i,p in enumerate(pages):
        r=once.meta[p]
        if r["hand"].isdigit():
            bins[r["hand"],r["section"],r["currier"]].append(i)
    ranks=np.tile(np.arange(len(pages),dtype=np.int16),(501,1))
    rng=np.random.default_rng(522)
    for ids in bins.values():
        ranks[1:,ids]=rng.permuted(ranks[1:,ids],axis=1)
    assert np.all(np.sort(ranks,axis=1)==ranks[0])
    return ranks


def compare(slots,keep,opening,pages,ranks):
    lookup={p:i for i,p in enumerate(pages)}
    where=defaultdict(set)
    for k,w in slots.items():
        where[w].add(lookup[k[0]])
    starts=[k for k in sorted(keep) if not k[2] and len(where[slots[k]])>1]
    words=sorted({slots[k] for k in starts})
    ids={w:i for i,w in enumerate(words)}
    flat=[]
    offsets=[]
    for w in words:
        offsets.append(len(flat))
        flat.extend(sorted(where[w]))
    idx=[ids[slots[k]] for k in starts]
    home=ranks[:,[lookup[k[0]] for k in starts]]
    values=ranks[:,flat]
    early=home==np.minimum.reduceat(values,offsets,axis=1)[:,idx]
    late=home==np.maximum.reduceat(values,offsets,axis=1)[:,idx]
    assert not (early & late).any()
    para=np.array([k in opening for k in starts])
    out=[]
    scores=[]
    for mask in (para,~para):
        a=early[:,mask].sum(axis=1)
        b=late[:,mask].sum(axis=1)
        scores.append(100*(a-b)/mask.sum())
        out.extend([mask.sum(),a[0],b[0],scores[-1][0]])
    diff=scores[0]-scores[1]
    return out+[diff[0],diff[1:].mean(),*np.quantile(diff[1:],[.025,.975]),int(sum(diff[1:]>=diff[0]))]


def rows():
    data=dict(once.books())
    real=data["Book"]
    tables={k:dict(once.positions(b)) for k,b in data.items()}
    keep=set.intersection(*(set(b) for b in tables.values()))
    opening={k for k in keep if not k[2] and real[k[:2]][0]}
    assert len(opening)==543 and len(keep)==25209
    writers=[k for k in tables if k.startswith("Writer ")]
    opts={key:[tables[k][key] for k in writers] for key in opening}
    rng=random.Random(521)
    seq={r["page"]:int(r["seq"]) for r in grid.read_tsv(grid.ORDERS) if r["order"]=="present"}
    for name in writers+["Book"]:
        slots=tables[name]
        by=defaultdict(list)
        for k in slots:
            by[k[0]].append(k)
        pages=sorted(by,key=lambda p:seq[p])
        ranks={k:rng.sample(range(len(writers)),len(writers)) for k in sorted(opening)}
        for which,rotation in [("Forward",0),("Half first",len(pages)//2)]:
            order=pages[rotation:]+pages[:rotation]
            sequence=[k for p in order for k in by[p]]
            mixes=shuffle(order)
            for rule in (["Book"] if name=="Book" else ["Usual","Random","Pages","All earlier"]):
                new=slots if rule=="Book" else first.choose(name,rule,sequence,slots,opts,opening,ranks)[0]
                yield [name,rule,which,*compare(new,keep,opening,order,mixes)]


if __name__=="__main__":
    data=list(rows())
    with (grid.ROOT/"meaning/first-later.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("book rule order starts early late score lines first last other gap mixed low high asmany".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for rule in ("Usual","Random","Pages","All earlier","Book"):
        for order in ("Forward","Half first"):
            v=np.array([r[3:] for r in data if r[1:3]==[rule,order]])
            print(rule,order,v.mean(axis=0).round(2),"range",v[:,8].min().round(2),v[:,8].max().round(2),
                  "above high",sum(v[:,8]>v[:,11]))
