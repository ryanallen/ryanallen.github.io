"""Do observed copies and nonsense lines still differ with inner edges held fixed?

    python tools/stack-fixed.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import random

shedy=importlib.import_module("stack-shedy")
mix=shedy.mix


class Keep:
    def __init__(self,rule):
        self.rng=np.random.default_rng(387)
        self.rule=rule

    def permuted(self,a,axis):
        assert axis==1
        out=a.copy()
        start=int(self.rule=="Both")
        stop=a.shape[1]-int(self.rule!="Free")
        if stop>start:
            out[:,start:stop]=self.rng.permuted(a[:,start:stop],axis=1)
        if self.rule!="Free":
            assert np.array_equal(a[:,-1],out[:,-1])
        if self.rule=="Both":
            assert np.array_equal(a[:,0],out[:,0])
        return out


def samples():
    yield from shedy.samples()
    rng=random.Random(396)
    for k in range(20):
        page=[]
        for j in range(24):
            row=[tuple(rng.choices("abcdef",k=4)) for i in range(6)]
            a,b=rng.sample(range(6),2)
            row[a]=("sh","e","d","y")
            row[b]=("q","o",*rng.choices("abcdef",k=2))
            page.append(row)
        yield "Anywhere",page,[(j,i) for i in range(24) for j in range(max(0,i-5),i)],str(k+1)


def main():
    old={(r["book"],r["distance"],r["rule"]):r for r in grid.read_tsv(grid.ROOT/"meaning/stack-shedy.tsv")}
    books=list(samples())
    rows=[]
    for edge in ("Free","Last","Both"):
        rng=Keep(edge)
        toy=[tuple("a"),tuple("bcdefgh"),tuple("a"),tuple("bcdefgh")]
        mix.totals(rng,[toy,toy],[(0,1)])
        data=defaultdict(list)
        for name,page,pairs,p in books:
            if pairs:
                data[name].append(shedy.score(page,pairs,rng))
        for name,parts in data.items():
            total=np.sum(parts,axis=0)
            for d,distance in enumerate(["Near","Far"]):
                for rule,v in zip(shedy.rules+["Only q"],[*total[d],total[d,0]-total[d,-1]]):
                    b=v[0]
                    fake=v[1:]
                    if name!="Anywhere" and rule!="Only q":
                        before=old[name,distance,rule]
                        assert b==int(before["hits"])
                        if edge=="Free":
                            assert np.isclose(fake.mean(),float(before["mixed"]))
                    r=[name,distance,edge,rule,b,fake.mean(),*np.quantile(fake,[.025,.975]),
                       len(fake),sum(fake>=b),sum(fake<=b)]
                    rows.append([round(float(x),5) if isinstance(x,float) else x for x in r])
                    if rule=="All" or (name=="Voynich B" and rule in ("Only q","Omit either")):
                        print(*rows[-1],flush=True)
    with (grid.ROOT/"meaning/stack-fixed.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book distance keep rule hits avg low high tries more less".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
