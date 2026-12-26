"""Keep every numbered spelling and compare which lines carry marked runs."""
from collections import defaultdict
import csv
import importlib
from itertools import groupby
import re

import grid
import numpy as np

groups = importlib.import_module("star-groups")
forms = importlib.import_module("star-d-forms")
a,b,c = "qokeey","qokeedy","qokee@152y"


def select(d,sheets):
    pages = defaultdict(list)
    for l,words in sorted(d.items()):
        p = l.split(".")[0]
        if p not in sheets:
            continue
        for ok,g in groupby(words,lambda w:bool(re.fullmatch(r"(?:[a-z]|@[0-9]{3})+",w))):
            row = list(g)
            if ok and len(row)>=3:
                pages[p].append((l,None,row))
    return pages


def measure(pages,sheets,rule,n=4999):
    labels = sorted(set(sheets.values()))
    mix = rule=="Two"
    rng = np.random.default_rng(727000)
    counts = np.zeros((n+1 if mix else 1,len(labels)),dtype=int)
    where = []
    for p,s in sorted(sheets.items()):
        flat = [w for _,_,row in pages[p] for w in row]
        pick = np.tile([w in (a,b) or (rule=="Three" and w==c) for w in flat],(len(counts),1))
        if mix:
            slots = [i for i,w in enumerate(flat) if w in (b,c)]
            k = flat.count(b)
            pick[1:,slots] = np.argsort(rng.random((n,len(slots))),axis=1)<k
            assert (pick.sum(axis=1)==pick[0].sum()).all()
        pos = 0
        for l,_,row in pages[p]:
            view = pick[:,pos:pos+len(row)]
            pos += len(row)
            if not view.any():
                continue
            hits = groups.mark(view)
            counts[:,labels.index(s)] += hits
            if hits[0]:
                where.append(l)
    total,high = counts.sum(axis=1),counts.max(axis=1)
    return [*counts[0],total[0],high[0],sum(l.startswith("f108v.") for l in where),
            len(counts)-1,int((total[1:]<=total[0]).sum()),int((high[1:]<=high[0]).sum()),
            " ".join(sorted(where,key=lambda l:(l.split(".")[0],int(l.split(".")[1]))))]


def rows():
    sheets,_ = groups.prev.omit.fake.aside.setup()
    ref = {(r["source"],r["spaces"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-groups.tsv")
           if r["move"]=="Singles" and r["lines"]=="All"}
    for name,space,pages,_,_ in forms.sites.sources():
        stats = measure(pages,sheets,"Plain")
        assert stats[:4]==[int(ref[name,space][k]) for k in ("t1","t2","t5","t6")]
        yield [name,space,"Plain",*stats]
    for label,space,d in forms.sources():
        if label=="Stars":
            for rule in ("Two","Three"):
                yield ["RF",space,rule,*measure(select(d,sheets),sheets,rule)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-marked.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule t1 t2 t5 t6 total high page tries low smaller where".split())
        wr.writerows(data)
    for r in data:
        print(*r)
