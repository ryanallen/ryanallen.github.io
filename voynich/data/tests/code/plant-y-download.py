"""Reproduce the page coin in the downloadable plant writer."""
import importlib
from statistics import mean
import csv
import grid

prior = importlib.import_module("plant-y-choice")
edge = prior.edge
code = edge.made.code.replace("new Writer(T,seed)", "new Writer(T,seed,{plantFavorites:true,plantY:rule==='Page'})")


def rows(script=code):
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    goals = {src:prior.stats(pages,ns)[:4] for src,(pages,ns) in prior.settings.copies().items()}
    for seed in range(818000,819200,100):
        for rule in ("Base","Page"):
            out = edge.warm.generate(t,seed,rule,w,script)
            if seed in (818000,818100):
                assert out==edge.warm.generate(t,seed,rule,w,prior.code)
            pages = edge.words(out,labels)
            scores = prior.stats(pages,names)[:4]
            for src,goal in goals.items():
                yield [src,seed,rule,*[round(z,6) for z in (*scores,*goal,abs(scores-goal).mean())]]


def save(data):
    with (grid.ROOT/"meaning/plant-y-download.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial rule rate spread fold sides book variation leaves back miss".split())
        wr.writerows(data)
    for src in ("ZL","IT","RF"):
        a,b = [[r for r in data if r[0]==src and r[2]==k] for k in ("Base","Page")]
        print(src,*[round(mean(r[-1] for r in group),4) for group in (a,b)],
              sum(v[-1]<u[-1] for u,v in zip(a,b,strict=True)))
        for group in (a,b):
            print(*[round(mean(r[i] for r in group),4) for i in range(3,11)])


if __name__=="__main__":
    save(list(rows()))
