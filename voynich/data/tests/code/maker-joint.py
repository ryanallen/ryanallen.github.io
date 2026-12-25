"""Keep both individual letters' scores fixed while breaking their pairing.

    python tools/maker-joint.py sources/corpora SCRATCH

Use the odd books from maker-split.py and complete fake books from joins-fresh.py.
"""
from collections import Counter
import csv
import grid
import importlib
from pathlib import Path
import re
import sys
import numpy as np

blind=importlib.import_module("maker-blind")
fresh=importlib.import_module("joins-fresh")
breaks=blind.breaks


class Even:
    def __init__(self,path):
        self.path=path

    def read_text(self,encoding):
        out=[]
        for line in self.path.read_text(encoding=encoding).splitlines():
            p=line[1:].partition(".")[0]
            assert p in breaks.wrap.d.MID.T.DEV
            if (86 if p=="fRos" else int(re.match(r"f(\d+)",p)[1]))%2==0:
                out.append(line)
        return "\n".join(out)


def learn(folder):
    c=Counter()
    for seed in blind.seeds:
        path=breaks.wrap.spread.split.filename(folder,"Usual",seed)
        trials,_=blind.matches(breaks.paragraphs(path),seed,100)
        c.update(blind.count(trials["Writer"]))
    assert sum(c.values())==3737*6
    return c


def rates(c,items,seed):
    endings=sorted({a for pair in items for a,b in pair})
    beginnings=sorted({b for pair in items for a,b in pair})
    odds={(a,b):blind.odds(c,(a,b)) for a in endings for b in beginnings}
    # Ranks preserve ties between equal fractions.
    ranks=[]
    for j in range(4):
        index={x:i for i,x in enumerate(sorted({o[j] for o in odds.values()}))}
        ranks.append([[index[odds[a,b][j]] for b in beginnings] for a in endings])
    ranks=np.array(ranks,dtype=np.int32)
    u,v=np.array([[endings.index(a) for a,b in pair] for pair in items]).T
    x,y=np.array([[beginnings.index(b) for a,b in pair] for pair in items]).T
    rng=np.random.default_rng(seed)
    shuffles=np.array([np.arange(len(items)),*[rng.permutation(len(items)) for _ in range(1000)]])
    values=[]
    for rank in ranks:
        d=rank[u,x[shuffles]]-rank[v,y[shuffles]]
        values.append(np.sum(1+np.sign(d),axis=1))
    last,first,separate,joint=values
    assert np.all(first==first[0]) and np.all(last==last[0])
    return np.array(values)


def output(seed,mode,n,v):
    points=50*v/n
    gain=points[3]-points[2]
    diff=v[3]-v[2]
    return [seed,mode,n,*[round(float(x),4) for x in points[:,0]],
            round(float(gain[0]),4),round(float(np.mean(gain[1:])),4),
            int(np.sum(diff[1:]>=diff[0]))]


def main():
    folder=Path(sys.argv[2])
    c=learn(folder)
    rows=[]
    sums=Counter()
    allbooks={m:np.zeros((4,1001),dtype=np.int64) for m in blind.modes}
    for s in fresh.seeds:
        trials,_=blind.matches(breaks.paragraphs(Even(fresh.book(folder,s))),s,100)
        for i,(mode,items) in enumerate(trials.items()):
            v=rates(c,items,s*10+i)
            sums[mode]+=len(items)
            allbooks[mode]+=v
            rows.append(output(s,mode,len(items),v))
    totals=[]
    for m in blind.modes:
        totals.append(output("All",m,sums[m],allbooks[m]))
        print(*totals[-1],sum(r[7]>0 for r in rows if r[1]==m))
    with (grid.ROOT/"meaning/maker-joint.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book cuts trials last first separate pair gain mixed high".split())
        w.writerows(totals+rows)
    print(len(totals)+len(rows))


if __name__=="__main__":
    main()
