"""Apply the fixed space test to ordinary lines with no break for a picture."""
import csv
import importlib

import grid
import numpy as np

units = importlib.import_module("plant-units")
direction = units.distinct.direction


def test(readable):
    t,w,_ = direction.ends.visitor.context()
    assert readable==set(w)
    _,old,_ = direction.layouts(t,w)
    prior = {key[:2] for block in old for piece in block[1:] for key in piece}
    blocks = []
    taken = set()
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        def line(row):
            n,_,_,g,l = row
            assert not g
            name = p[0],l
            assert name not in prior and name not in taken
            taken.add(name)
            # The final position is skipped by the picture test. Leave it empty
            # so every real space in the line is considered.
            return [(p[0],l,j) for j in range(n)]+[None]
        i = 0
        while i+1<len(ls):
            a,b = ls[i:i+2]
            if not (a[2] or b[1] or a[3] or b[3]) and min(a[0],b[0])>=2:
                blocks.append((p[1],line(a),[],line(b),[]))
                i += 2
            else:
                i += 1
    print(len(blocks),len(taken),len(prior))
    check = units.test(readable)
    return lambda raw,oldblocks,where,words:check(raw,blocks,where,words)


if __name__=="__main__":
    data = list(units.distinct.rows(test))
    with (grid.ROOT/"meaning/plant-clear-lines.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed rule size blocks sheets choices unequal wins losses gain".split())
        wr.writerows(data)
    for row in data[:4]:
        x = [r[-1] for r in data if r[2:4]==row[2:4] and r[0]=="Fresh"]
        print(row,round(np.mean(x),5),max(x),sum(v>=row[-1] for v in x))
    for name in dict.fromkeys(r[0] for r in data):
        x = [r[-1] for r in data if r[0]==name and r[2]=="Letters" and r[3]==2]
        print(name,round(np.mean(x),4),sum(v>0 for v in x))
