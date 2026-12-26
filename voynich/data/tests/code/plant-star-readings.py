"""Compare each source reading with every target reading on matched pages."""
from itertools import permutations
from statistics import mean
import importlib
import csv
import grid

baths = importlib.import_module("plant-star-baths")
take = baths.inside.books.take


def readings():
    copies = {}
    for src,num,pages,groups in baths.samples():
        copies[src] = {s:[ws for p in ps for ws in take(pages[p],190 if s.startswith("M") else 320)]
                       for s,ps in groups.items()}
        if len(copies)==3:
            break
    return copies


def matches(source,lines):
    known = {w for ws in source for w in ws if w.isalpha()}
    pairs = {(x,y) for ws in source for x,y in zip(ws,ws[1:]) if x in known and y in known and x!=y}
    eligible,hits = set(),set()
    for i,ws in enumerate(lines):
        local = set(ws)&known
        if len(local)>=2:
            eligible.add(i)
            if any(p in pairs for p in permutations(local,2)):
                hits.add(i)
    return eligible,hits


def rows():
    copies = readings()
    with (grid.ROOT/"meaning/plant-star-baths.tsv").open(encoding="utf8") as f:
        check = {(r["source"],r["sheet"]):(int(r["eligible"]),int(r["possible"]))
                 for r in csv.DictReader(f,delimiter="\t") if r["bath"]=="All" and r["run"]=="0"}
    for target,pages in copies.items():
        for s,lines in pages.items():
            if not s.startswith("T"):
                continue
            for src,ref in copies.items():
                chances,actual = set(),set()
                marks = 0
                for k,source in ref.items():
                    if k.startswith("M"):
                        marks += sum(not w.isalpha() for ws in source for w in ws)
                        e,h = matches(source,lines)
                        chances.update((k,i) for i in e)
                        actual.update((k,i) for i in h)
                if src==target:
                    assert check[src,s]==(len(chances),len(actual))
                if src=="ZL":
                    baseline = actual
                yield [target,src,s,marks,sum(not w.isalpha() for ws in lines for w in ws),len(chances),
                       len(actual),len(baseline-actual),len(actual-baseline),round(100*len(actual)/len(chances),5)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-readings.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("stars baths sheet source target eligible possible lost gained rate".split())
        wr.writerows(data)
    for t in ("ZL","IT","RF"):
        for s in ("ZL","IT","RF"):
            sub = [r for r in data if r[:2]==[t,s]]
            d = mean(r[-1] for r in sub if r[2]!="T2")-next(r[-1] for r in sub if r[2]=="T2")
            print(t,s,round(d,4),sub[0][3],sum(r[4] for r in sub),sum(r[7] for r in sub),sum(r[8] for r in sub))
