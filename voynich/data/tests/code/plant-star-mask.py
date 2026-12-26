"""Mask frequent reference words, leaving their places unfilled."""
from collections import Counter
import csv
import importlib
import grid

trial = importlib.import_module("plant-star-source")


def scores(refs,stars,pages):
    targets = {s:[ws for p in ps for ws in trial.take(pages[p],320)] for s,ps in stars.items()}
    for name,sets in refs.items():
        samples = [trial.take([ws for p in part for ws in pages[p]],436) for part in sets]
        common = Counter(w for lines in samples for ws in lines for w in ws if w.isalpha())
        top = sorted(common,key=lambda w:(-common[w],w))
        for k in (0,1,10):
            omit = set(top[:k])
            masked = [[[w if w not in omit else "-" for w in ws] for ws in lines] for lines in samples]
            for s,target in targets.items():
                r = list(map(sum,zip(*(trial.previous.counts(lines,target) for lines in masked))))
                assert r[2]
                yield [name,s,k," ".join(top[:k]) or "-",*r,round(100*r[1]/3840,4),round(100*r[3]/r[2],4)]


def rows(starts):
    for src,num,refs,stars,pages in trial.inputs(starts):
        for r in scores(refs,stars,pages):
            yield [src,num,*r]


if __name__=="__main__":
    data = list(rows(range(888000,889600,100)))
    with (grid.ROOT/"meaning/plant-star-mask.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run kind sheet omit words lines familiar eligible possible adjacent known rate".split())
        wr.writerows(data)
    for k in (0,1,10):
        def diff(src,num):
            sub = [r for r in data if r[0]==src and r[1]==num and r[4]==k]
            return [trial.gap([r for r in sub if r[2]==name],-1) for name in ("Plants A","Plants B","Baths")]
        fakes = [diff("Fake",n) for n in range(888000,889600,100)]
        for src in ("ZL","IT","RF"):
            a,b,c = diff(src,0)
            print(k,src,round(a,2),round(b,2),round(c,2),sum(x[2]>=c for x in fakes),
                  sum(x[2]-x[1]>=c-b for x in fakes))
