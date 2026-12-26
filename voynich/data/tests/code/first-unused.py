"""Can a preference for unused words make the rare opening words in a fake?"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import numpy as np
import random
import re

once=importlib.import_module("first-once")


def shape(w):
    letters=re.findall(r"c[ktpf]h|[cs]h|.",w)
    return letters[0],len(letters)


def choose(name,rule,order,slots,opts,opening,ranks):
    old=set()
    seen=set()
    last=None
    out={}
    choices=0
    for key in order:
        p=key[0]
        if p!=last:
            if rule=="Pages":
                old.update(seen)
            last=p
        word=slots[key]
        if key in opening and key in ranks:
            candidates=[opts[key][i] for i in ranks[key] if shape(opts[key][i])==shape(word)]
            choices+=int(len(set(candidates))>1)
            if rule!="Usual":
                banned=old if rule=="Pages" else seen
                word=next((w for w in candidates if rule=="Random" or w not in banned),candidates[0])
            assert shape(word)==shape(slots[key])
        out[key]=word
        seen.add(word)
    return out,choices


def measure(slots,keep,opening):
    counts=Counter(slots.values())
    by=defaultdict(Counter)
    for key,w in slots.items():
        by[key[0]][w]+=1
    plain=[k for k in keep if k[2]==0 and k not in opening]
    matching=defaultdict(list)
    for key in sorted(keep):
        if key[2]==0:
            matching[(key[0],*shape(slots[key]))].append(key)
    hits=total=expected=0
    for ks in matching.values():
        starts=[k for k in ks if k in opening]
        if 0<len(starts)<len(ks):
            total+=len(starts)
            hits+=sum(counts[slots[k]]==1 for k in starts)
            expected+=len(starts)*sum(counts[slots[k]]==1 for k in ks)/len(ks)
    n=sum(counts[slots[k]]==1 for k in opening)
    return [n,100*n/len(opening),100*np.mean([counts[slots[k]]==1 for k in plain]),
            len(counts),100*sum(sum(c.values())-len(c) for c in by.values())/len(slots),
            total,100*(hits-expected)/total]


def rows():
    data=dict(once.books())
    real=data["Book"]
    tables={k:dict(once.positions(b)) for k,b in data.items()}
    keep=set.intersection(*(set(b) for b in tables.values()))
    opening={k for k in keep if not k[2] and real[k[:2]][0]}
    assert len(opening)==543 and len(keep)==25209
    yield ["Book","Book","-",0,*measure(tables["Book"],keep,opening)]
    writers=[k for k in tables if k.startswith("Writer ")]
    opts={key:[tables[k][key] for k in writers] for key in opening}
    rng=random.Random(521)
    seq={r["page"]:int(r["seq"]) for r in grid.read_tsv(grid.ORDERS) if r["order"]=="present"}
    for name in writers:
        slots=tables[name]
        by=defaultdict(list)
        for k in slots:
            by[k[0]].append(k)
        pages=sorted(by,key=lambda p:seq[p])
        assert len(pages)==len(set(pages))
        ranks={k:rng.sample(range(len(writers)),len(writers)) for k in sorted(opening)}
        for which,rotation in [("Forward",0),("Half first",len(pages)//2)]:
            order=[k for p in pages[rotation:]+pages[:rotation] for k in by[p]]
            for rule in ("Usual","Random","Pages","All earlier"):
                new,choices=choose(name,rule,order,slots,opts,opening,ranks)
                assert len(new)==len(slots) and all(k in opening or new[k]==w for k,w in slots.items())
                if rule=="Usual":
                    assert new==slots
                yield [name,rule,which,choices,*measure(new,keep,opening)]


if __name__=="__main__":
    data=list(rows())
    print(data[0])
    with (grid.ROOT/"meaning/first-unused.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("book rule order choice once percent other types repeats matched gap".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for rule in ("Usual","Random","Pages","All earlier"):
        for order in ("Forward","Half first"):
            v=np.array([r[3:] for r in data if r[1:3]==[rule,order]])
            print(rule,order,v.mean(axis=0).round(3),v[:,1].min(),v[:,1].max())
