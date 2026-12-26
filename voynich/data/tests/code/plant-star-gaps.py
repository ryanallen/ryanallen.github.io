"""Keep as many plain words per line as the readings share and randomize which."""
import csv
import importlib
import random
from statistics import mean
import grid

prior = importlib.import_module("plant-star-common")


def gap(parts):
    return next(r[-1] for r in prior.measure(parts) if r[0]=="T2")


def mask(full,agreed,rng):
    result = {}
    for s,lines in full.items():
        result[s] = []
        for ws,keep in zip(lines,agreed[s],strict=True):
            assert len(ws)==len(keep)
            good = [j for j,w in enumerate(ws) if w.isalpha()]
            take = set(rng.sample(good,sum(w.isalpha() for w in keep)))
            result[s].append([w if i in take else "-" for i,w in enumerate(ws)])
    return result


def choose(full,other,mode):
    return {k:(v if mode=="Both" or mode==k[0] else full[k]) for k,v in other.items()}


def rows():
    data = {(mode,src):parts for mode,src,parts in prior.selected(prior.read())}
    for src in ("ZL","IT"):
        full = data["Lines",src]
        agreed = data["Words",src]
        rng = random.Random(876)
        initial = gap(full)
        modes = ("M","T","Both")
        expected = {k:gap(choose(full,agreed,k)) for k in modes}
        for trial in range(1,200):
            mixed = mask(full,agreed,rng)
            for k in modes:
                yield [src,k,trial,initial,expected[k],gap(choose(full,mixed,k))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-gaps.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source mode run full agreed mixed".split())
        wr.writerows(data)
    for r in data[:3]+data[597:600]:
        vals = [q[-1] for q in data if q[:2]==r[:2]]
        print(*r[:5],round(mean(vals),4),sum(x<=r[-2] for x in vals))
