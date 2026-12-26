"""Match the rarer word's frequency before comparing joins across and down."""
from collections import Counter,defaultdict
import csv
import importlib

import grid
import numpy as np

direction = importlib.import_module("plant-direction")


def measure(edges):
    def compare(raw,blocks,where,words):
        left,right = defaultdict(Counter),defaultdict(Counter)
        for s,x,y in edges:
            left[words[x]][s] += 1
            right[words[y]][s] += 1
        hist = np.zeros((2,5,3),dtype=int)
        for sheet,a,b,c,d in blocks:
            for i,x,y in [(0,a,b),(0,c,d),(1,a,c),(1,b,d)]:
                p,q = words[x[-1]],words[y[0]]
                u,v = left[p],right[q]
                freq = min(sum(u.values())-u[sheet],sum(v.values())-v[sheet])
                j = sum(freq>=cut for cut in (1,2,5,16))
                common = bool((u.keys()&v.keys())-{sheet})
                hit = bool(where.get((p,q),set())-{sheet})
                assert not hit or (common and freq>0)
                hist[i,j] += [1,int(common),int(hit)]
        assert list(hist[:,:,2].sum(1))==[sum(raw[4:6]),sum(raw[8:10])]
        return raw[:2],hist
    return compare


def rows():
    t,w,_ = direction.ends.visitor.context()
    edges = direction.layouts(t,w)[2]
    allruns = direction.rows(measure(edges))
    head,book = next(allruns)
    for (name,seed),sample in [(head,book),*allruns]:
        take = np.minimum(book[:,:,0].min(0),sample[:,:,0].min(0))
        rng = np.random.default_rng(seed+637000)
        draws = np.zeros((2,999),dtype=int)
        for i in range(2):
            for j,n in enumerate(take):
                if n:
                    count,_,hits = sample[i,j]
                    draws[i] += rng.hypergeometric(hits,count-hits,n,size=999)
        for i,way in enumerate(("Across","Down")):
            yield [name,seed,way,*sample[i,:,0],sum(sample[i,:,1]),sum(sample[i,:,2]),
                   sum(take),sum(take[1:]),round(float(draws[i].mean()),5),
                   sum(draws[i]>draws[1-i]),sum(draws[i]==draws[1-i])]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-rare-pairs.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed way zero one few some many common hits picked possible average wins ties".split())
        wr.writerows(data)
    print(data[:2])
    for source in dict.fromkeys(row[0] for row in data):
        a,b = [np.array([r[3:] for r in data if r[0]==source and r[2]==way]) for way in ("Across","Down")]
        print(source,"missing",a[:,0].mean(),b[:,0].mean(),"eligible",a[:,8].mean(),
              "matches",a[:,9].mean(),b[:,9].mean(),"wins",a[:,10].mean(),b[:,10].mean(),
              "lead",sum(a[:,9]>b[:,9]),sum(a[:,9]<b[:,9]))
