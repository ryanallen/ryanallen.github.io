"""Use the exact short spellings from each half of the plant sheets."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

halves = importlib.import_module("plant-halves")
final = halves.final


def measure(a,b):
    dif = 100*(a/a.sum(1,keepdims=True)-b/b.sum(1,keepdims=True))
    full = np.abs(dif).sum(1)/2
    rest = (np.abs(dif[:,3:]).sum(1)+np.abs(dif[:,:3].sum(1)))/2
    return [full.mean(), rest.mean(),np.abs(dif[:,0]).mean(),np.abs(dif[:,1:3].sum(1)).mean()]


def rows():
    t,w,_ = final.ends.visitor.context()
    keys,mask = halves.places(t,w)
    vocab = set(w.values())
    def counts(ws):
        return [final.clips.inventory(ws[k] for k in group) for group in keys]
    ref = counts(w)
    def compare(item):
        rule,seed = item
        words = final.ends.warm.generate(dict(t,on=False),seed,rule,w,final.code) if seed else w
        fake = counts(words)
        kinds = ["*","dy","sy"]
        kinds.extend(sorted(set().union(*ref,*fake)-set(kinds)))
        def split(c):
            x = np.array([[row[k] for k in kinds] for row in c])
            return np.vstack((mask,~mask)).astype(int)@x
        real,sample = split(ref),split(fake)
        assert np.array_equal(real.sum(1),sample.sum(1))
        total = sample[0]+sample[999]
        assert total.sum()==378
        unseen = sum(total[i] for i,k in enumerate(kinds) if i and k not in vocab)
        return [rule,seed,378-total[0],total[1],total[2],unseen,
                *measure(real,np.roll(sample,999,axis=0))]
    yield compare(("Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(compare,[(r,623000+100*i) for i in range(16) for r in ("Usual","ThirdEnd")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-sheets.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed tiny dy sy unseen all rest short both".split())
        for row in data:
            wr.writerow([*row[:6],*np.round(row[6:],6)])
    print(data[0])
    x,y = (np.array([row[2:] for row in data[i::2]]) for i in (1,2))
    print(x.mean(0),y.mean(0),np.sum(y<x,axis=0),np.sum(y==x,axis=0))
