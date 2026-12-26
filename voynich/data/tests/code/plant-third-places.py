"""Locate repeated runs of three words and check their immediate neighbors."""
from collections import defaultdict
import csv
import importlib

import grid

third = importlib.import_module("plant-third")
direction = third.direction


def rows():
    t,w,_ = direction.ends.visitor.context()
    _,_,edges = direction.layouts(t,w)
    right = {x:y for _,x,y in edges}
    left = {y:x for _,x,y in edges}
    with (grid.ROOT/"meaning/plant-third.tsv").open(encoding="utf8") as f:
        reference = {(r["source"],int(r["seed"])):(int(r["all"]),int(r["distinct"]))
                     for r in csv.DictReader(f,delimiter="\t")}
    for name,seed,code in [("Book",0,None),("Past",652000,third.memory.continuous),("More",652000,third.linger)]:
        words = direction.ends.warm.generate(dict(t,on=False),seed,name,w,code) if seed else w
        groups = defaultdict(list)
        for s,x,y in edges:
            if y in right:
                z = right[y]
                key = words[x],words[y],words[z]
                groups[key].append((s,x,words.get(left.get(x)),words.get(right.get(z))))
        n = k = 0
        for triple,items in sorted(groups.items()):
            if len({v[0] for v in items})<2:
                continue
            k += 1
            for sheet,(page,line,pos),a,b in items:
                n += 1
                before = int(a is not None and any(s!=sheet and u==a for s,_,u,_ in items))
                after = int(b is not None and any(s!=sheet and v==b for s,_,_,v in items))
                yield [name,seed,k,sheet,line,pos+1,a or "-",*triple,b or "-",before,after]
        assert (n,k)==reference[name,seed]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-third-places.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed group sheet line word before first second third after left right".split())
        wr.writerows(data)
    print(len(data))
    for row in data:
        print(*row)
