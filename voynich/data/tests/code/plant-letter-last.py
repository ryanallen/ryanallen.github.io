"""Compare placements with and without a shared final letter on the same sheets."""
import importlib
import csv
from statistics import mean
import grid

apart = importlib.import_module("plant-letter-apart")


def rows():
    for src,seed,pages,names in apart.cases(range(819000,820200,100)):
        sub = apart.select(pages,names)
        for take in (0,15,-15):
            sets = {k:dict(apart.sheets(sub,names,take,k)) for k in ("Same","Different")}
            keep = sorted(sets["Same"].keys() & sets["Different"].keys())
            assert len(keep)>1
            for label,scores in sets.items():
                result = apart.score({k:scores[k] for k in keep})
                yield [src,seed,"Last" if take>0 else "First" if take<0 else "All",label,*result]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-last.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial target ending sheets right mixed low high wins ways matches".split())
        wr.writerows(data)
    for r in data:
        if not r[1]:
            sims = [[t[5] for t in data if t[0]==k and t[2:4]==r[2:4]] for k in ("Usual","Page")]
            print(*r,*[(round(mean(v),3),sum(x>=r[5] for x in v)) for v in sims])
