"""Combine a short-word preference in the middle with favorites before plants."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

inner = importlib.import_module("plant-inner")
bank = inner.bank
ends = inner.ends
code = inner.code.replace("  lines.push","  w.p.pictureList=true;\n  lines.push")
assert "w.p.pictureList=true;" in code


def rows():
    t,w,score = ends.visitor.context()
    keys = [(p[0],l,i) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
            for n,_,_,g,l in ls for i in range(1,n-1)
            if i not in g and i+1 not in g and (p[0],l,i) in w]
    near = [k for page in bank.places(t,w).values() for _,k,g in page if g==1]
    assert len(keys)==3425 and len(near)==378
    vocab = set(w.values())
    def counts(words,where):
        return bank.clips.inventory(words[k] for k in where)
    ref = counts(w,keys)
    at = counts(w,near)
    def trial(job):
        on,rule,seed = job
        words = ends.warm.generate(dict(t,on=on),seed,rule,w,code) if seed else w
        c = counts(words,keys)
        d = counts(words,near)
        s = score(words)
        tiny = len(keys)-c["*"]
        unseen = sum(n for u,n in c.items() if u!="*" and u not in vocab)
        return [int(on),rule,seed,tiny,sum((c-ref).values()),100*unseen/tiny,
                np.mean([len(bank.clips.signs(words[k])) for k in keys]),
                s[0],sum((d-at).values()),d["dy"],d["sy"],s[5],s[6]]
    yield trial((False,"Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(on,r,641000+100*j) for j in range(16)
                                   for on in (False,True) for r in ("Usual","Short")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-both-short.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("extra rule seed tiny changes unfamiliar length near moves dy sy repeat pairs".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,(float,np.floating)) else v for v in row])
    print(data[0])
    for j in (1,3):
        a,b = (np.array([r[3:] for r in data[i::4]]) for i in (j,j+1))
        print(j,a.mean(0).round(5),b.mean(0).round(5),np.sum(abs(b-data[0][3:])<abs(a-data[0][3:]),axis=0))
