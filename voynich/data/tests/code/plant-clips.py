"""Try clipping invented words at picture gaps without passing on the cuts."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

ends = importlib.import_module("plant-ends")
signs = importlib.import_module("plant-join").signs


def inventory(words):
    return Counter(w if len(signs(w))<=2 else "*" for w in words)


def clip(word,n,rule,r):
    v = signs(word)
    if rule=="First":
        out = v[:n]
    elif rule=="Last":
        out = v[-n:]
    elif rule=="Edges":
        out = [v[0]] if n==1 else [v[0],v[-1]]
    elif rule=="Random":
        i = int(r*(len(v)-n+1))
        out = v[i:i+n]
    else:
        raise ValueError(rule)
    return "".join(out)


def rows():
    t,w,_ = ends.visitor.context()
    near = [(p[0],l,i-1) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
            for n,_,_,g,l in ls for i in g if i>1 and (p[0],l,i-1) in w]
    assert len(near)==378
    actual = [w[k] for k in near]
    ref = inventory(actual)
    vocab = set(w.values())
    def stats(seed,rule,size,ws,cuts):
        counts = inventory(ws)
        tiny = len(ws)-counts["*"]
        missed = sum(n for u,n in counts.items() if u!="*" and u not in vocab)
        return [rule,size,seed,cuts,tiny,np.mean([len(signs(u)) for u in ws]),
                *[counts[u] for u in ("s","sy","d","dy")],sum((counts-ref).values()),missed]
    yield stats(0,"Book","Whole",actual,0)
    def trial(seed):
        values = ends.warm.generate(dict(t,on=False),seed,"Little",w,ends.code)
        full = [values[k] for k in near]
        rng = random.Random(seed)
        keys = {i:(1 if rng.random()<.25 else 2,rng.random()) for i,u in enumerate(full)
                if len(signs(u))>2 and rng.random()<1/16}
        rows = [stats(seed,"Usual","Whole",full,0)]
        for size in ("Two","Both"):
            for rule in ("First","Last","Edges","Random"):
                words = full.copy()
                for i,(n,r) in keys.items():
                    words[i] = clip(full[i],2 if size=="Two" else n,rule,r)
                rows.append(stats(seed,rule,size,words,len(keys)))
        return rows
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,[611000+i*100 for i in range(16)]):
            yield from batch


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-clips.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule size seed cuts tiny mean s sy d dy moves unseen".split())
        for r in data:
            wr.writerow([*r[:5],round(float(r[5]),6),*r[6:]])
    print(data[0])
    for j in range(9):
        x = np.array([row[3:] for row in data[1+j::9]])
        print(*data[1+j][:2],x.mean(0).round(4),
              "wins",sum(x[:,-2]<[row[-2] for row in data[1::9]]))
