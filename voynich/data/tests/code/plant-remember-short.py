"""Compare short-word preferences in a writer that remembers earlier pages."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

memory = importlib.import_module("plant-memory")
length = importlib.import_module("plant-repeat-size")
both = length.both
code = memory.continuous.replace("seed+2,{}", "seed+2,T.on?{longStart:true,secondTurn:true}:{}")
code = code.replace("w.p.earlierPairs=rule==='Past';","w.p.earlierPairs=true;"+both.inner.extra)
assert code.count("w.p.earlierPairs=true;")==code.count("T.lengths.mid=chosen")==code.count("longStart:true")==1


def rows():
    t,w,count = memory.direction.ends.visitor.context()
    _,score = memory.mixed.measure(t,w)
    keys = [(p[0],l,i) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
            for n,_,_,g,l in ls for i in range(1,n-1)
            if i not in g and i+1 not in g and (p[0],l,i) in w]
    assert len(keys)==3425
    def trial(job):
        on,rule,seed = job
        words = both.ends.warm.generate(dict(t,on=on),seed,rule,w,code) if seed else w
        lead = score(rule,seed,words)[-1]
        c = count(words)
        small = sum(len(both.bank.clips.signs(words[k]))<=2 for k in keys)
        total,anyshort,_,_,_,twice = length.counts(words)
        return [int(on),rule,seed,small,c[0],total,anyshort,twice,round(c[5],6),lead]
    ref = trial((False,"Book",0))
    assert ref[3:6]==[409,80,17] and ref[-1]==3.003003
    yield ref
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(on,r,650000+100*j) for j in range(16)
                                   for on in (False,True) for r in ("Usual","Short")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-remember-short.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("extra rule seed small near repeats any both page lead".split())
        wr.writerows(data)
    print(data[0])
    for j in range(1,5):
        a = np.array([row[3:] for row in data[j::4]])
        err = abs(a-data[0][3:])
        print(j,a.mean(0).round(5),err.mean(0).round(5),sum((err[:,-1]<=1)&(err[:,2]<=5)))
        if j%2==0:
            print("Closer",np.sum(err<prior,axis=0))
        prior = err
