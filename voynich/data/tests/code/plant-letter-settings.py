"""Vary the strength of letter preferences on a folded sheet."""
from collections import Counter
from statistics import mean
import importlib
import csv
import numpy as np
import grid

prior = importlib.import_module("plant-favorites-here")
edge = prior.edge
code = edge.made.code.replace("new Writer(T,seed)", """new Writer(T,seed,{
  plantFavorites:true,
  sigma_e:rule==='Less'||rule==='Together'?0.30:0.45,
  sigma_style:rule==='More'||rule==='Together'?0.40:0.30
})""")
settings = ("Base","Less","More","Together")


def common(pages):
    c = Counter(x for ws in pages.values() for w in ws for x in set(w))
    n = sum(map(len,pages.values()))
    return {x for x,v in c.items() if .05*n<=v<=.95*n}


def measure(pages,names,letters):
    assert len(pages)==76
    x = np.array([[100*sum(c in w for w in ws)/len(ws) for c in letters] for ws in pages.values()])
    return x.std(axis=0),x.mean(axis=0),np.array(prior.measure(pages,names)[:12])


def inputs(starts):
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    assert t["settings"]["sigma_e"]==.45 and t["settings"]["sigma_style"]==.30
    for seed in starts:
        for rule in settings:
            out = edge.warm.generate(t,seed,rule,w,code)
            if seed==starts[0] and rule=="Base":
                assert out==edge.warm.generate(t,seed,"Both",w,prior.code)
            yield seed,rule,edge.words(out,labels),names


def copies():
    return {src:(pages,names) for src,pages,names,*_ in prior.prior.ranks.prior.test.size.sample()}


def rows():
    real = copies()
    letters = sorted(set.intersection(*(common(pages) for pages,_ in real.values())))
    goals = {src:measure(pages,names,letters) for src,(pages,names) in real.items()}
    for seed,rule,pages,names in inputs(range(805000,805800,100)):
        s,r,w = measure(pages,names,letters)
        for src,(a,b,c) in goals.items():
            changes = [np.abs(s-a).mean(),np.abs(r-b).mean(),np.abs(w[:5]-c[:5]).sum(),
                       np.abs(w[6:]/c[6:]-1).sum()]
            for i,x in enumerate(letters):
                yield [src,seed,rule,x,*[round(z,6) for z in (a[i],s[i],b[i],r[i],*changes)]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-settings.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial rule letter book fake rate made spread means shares rest".split())
        wr.writerows(data)
    for src in ("ZL","IT","RF"):
        base = [r for r in data if r[0]==src and r[2]=="Base" and r[3]=="e"]
        for rule in settings:
            rs = [r for r in data if r[0]==src and r[2]==rule and r[3]=="e"]
            print(src,rule,len(rs),*[round(mean(r[i] for r in rs),4) for i in [4,5,8,9,10,11]],
                  *[sum(r[i]<t[i] for r,t in zip(rs,base,strict=True)) for i in range(8,12)])
