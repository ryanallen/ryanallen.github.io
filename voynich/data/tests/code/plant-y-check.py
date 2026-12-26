"""Compare a fresh page preference for y with identical tosses for n."""
from statistics import mean
import csv
import importlib
import numpy as np
import grid

prior = importlib.import_module("plant-y-choice")
edge = prior.edge
rules = ("Base","Page","Other")
code = prior.code.replace("rule==='Page'?b", "(rule==='Page'||rule==='Other')?b").replace(
    "word.endsWith('y')","word.endsWith(rule==='Other'?'n':'y')")


def metrics(pages,names):
    s,_,c = prior.settings.measure(pages,names,prior.home.letters)
    return prior.stats(pages,names),s,c


def inputs():
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    for seed in range(812000,813200,100):
        for rule in rules:
            out = edge.warm.generate(t,seed,rule,w,code)
            if seed==812000 and rule!="Other":
                assert out==edge.warm.generate(t,seed,rule,w,prior.code)
            yield seed,rule,edge.words(out,labels),names


def rows():
    goals = {src:metrics(pages,names) for src,(pages,names) in prior.settings.copies().items()}
    for seed,rule,pages,names in inputs():
        y,s,c = metrics(pages,names)
        for src,(goal,a,b) in goals.items():
            d = abs(y-goal)
            yield [src,seed,rule,*[round(z,6) for z in (*d,d[:4].mean(),d[4:].mean(),
                    abs(s-a).mean(),abs(c[:5]-b[:5]).sum(),abs(c[6:]/b[6:]-1).sum())]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-y-check.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial rule rate spread fold sides across back error rare letters shares other".split())
        wr.writerows(data)
    for src in ("ZL","IT","RF"):
        base = [r for r in data if r[0]==src and r[2]=="Base"]
        for rule in rules:
            sub = [r for r in data if r[0]==src and r[2]==rule]
            print(src,rule,*[round(mean(col),4) for col in list(zip(*sub))[3:]],
                  *[sum(r[i]<u[i] for r,u in zip(sub,base)) for i in range(9,14)])
