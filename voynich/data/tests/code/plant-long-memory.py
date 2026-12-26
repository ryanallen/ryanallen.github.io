"""Try remembering one more word with all the optional plant choices."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

different = importlib.import_module("plant-three-different")
memory = different.freq.third.memory
direction = memory.direction
signs = memory.mixed.signs
code = memory.continuous.replace("seed+2,{}", "seed+2,{longStart:true,secondTurn:true}").replace(
    "w.p.earlierPairs=rule==='Past';","""w.p.earlierPairs=true;
w.p.shortInside=true;
w.p.stay=rule==='More'?0.1:0;""")
assert code.count("w.p.stay=")==code.count("w.p.shortInside=true")==code.count("longStart:true")==1


def rows():
    t,w,count = direction.ends.visitor.context()
    _,score = memory.mixed.measure(t,w)
    triples = different.measure(t,w)
    keys = [(p[0],l,i) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
            for n,_,_,g,l in ls for i in range(1,n-1)
            if i not in g and i+1 not in g and (p[0],l,i) in w]
    assert len(keys)==3425
    def trial(job):
        rule,seed = job
        words = direction.ends.warm.generate(dict(t,on=True),seed,rule,w,code) if seed else w
        runs = triples(rule,seed,words)
        c = count(words)
        small = sum(len(signs(words[k]))<=2 for k in keys)
        return [*runs[:6],c[6],small,c[0],score(rule,seed,words)[-1]]
    ref = trial(("Book",0))
    assert ref[2:]==[6,6,6,4,17,409,80,3.003003]
    yield ref
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(r,662000+100*j) for j in range(24) for r in ("Past","More")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-long-memory.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed runs different word pair repeats small near gain".split())
        wr.writerows(data)
    print(data[0])
    for j in range(1,3):
        a = np.array([r[2:] for r in data[j::2]])
        err = abs(a-data[0][2:])
        print(data[j][0],a.mean(0).round(5),err.mean(0).round(5),sum(a[:,1]>=6))
        if j==2:
            print("Better",np.sum(err<old,axis=0),"Tied",np.sum(err==old,axis=0))
        old = err
