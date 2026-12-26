"""Which lengths contribute extra signs inside lines of made-up plant writing?"""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

size = importlib.import_module("plant-size")


def stats(book,draws):
    n = book.sum()
    assert np.all(draws.sum(axis=1)==n)
    lengths = np.arange(len(book))
    target = book[:3].sum()
    changes = []
    for draw in draws:
        assert 0<draw[:3].sum()<target<n
        fixed = np.r_[book[:3], draw[3:]*(n-target)/draw[3:].sum()]
        assert np.isclose(fixed.sum(),n)
        changes.append(fixed)
    for name,group in [("Writer",draws),("Match",np.array(changes))]:
        extra = (group-book)*(lengths-4)
        assert np.allclose(extra.sum(1),(group-book)@lengths)
        print(name,"excess",extra.sum(1).mean(),extra.sum(1).min(),extra.sum(1).max())
        for i in range(1,len(book)):
            if book[i] or group[:,i].sum():
                yield [name,i,book[i],group[:,i].mean(),extra[:,i].mean(),
                       int((group[:,i]>book[i]).sum()),int((group[:,i]<book[i]).sum())]


def rows():
    warm = size.warm
    t,w,s = warm.long.layout()
    t,w,s = warm.subset(t,"Plants",w,s)
    pos,_ = size.places(t,w,s)
    locations = list(w)
    keys = [locations[i] for i in pos["Middle"]]
    with (grid.ROOT/"meaning/plant-size.tsv").open(encoding="utf8") as f:
        previous = {int(r["seed"]):int(r["signs"]) for r in csv.DictReader(f,delimiter="\t") if r["place"]=="Middle"}

    def count(seed):
        words = warm.generate(t,seed,"Sheet",w,size.node) if seed else w
        lens = [warm.long.unused.shape(words[k])[1] for k in keys]
        assert sum(lens)==previous[seed]
        return np.bincount(lens)

    with ThreadPoolExecutor(3) as pool:
        counts = list(pool.map(count,previous))
    assert next(iter(previous))==0
    width = max(map(len,counts))
    data = np.array([np.pad(r,(0,width-len(r))) for r in counts])
    yield from stats(data[0],data[1:])


if __name__ == "__main__":
    assert abs(sum(row[4] for row in stats(np.array([0,1,1,1,1]),np.array([[0,1,0,1,2]])) if row[0]=="Writer")-2)<1e-9
    data = list(rows())
    with (grid.ROOT/"meaning/plant-small.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("test length book made extra above below".split())
        for row in data:
            line = [round(float(v),5) if isinstance(v,float) else v for v in row]
            wr.writerow(line)
            if row[0]=="Writer":
                print(*line)
