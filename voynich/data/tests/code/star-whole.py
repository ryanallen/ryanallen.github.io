"""Compare groups drawn from one physical sheet with groups in invented writing."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

even = importlib.import_module("star-even")


def rows():
    fake = even.draw.match.fake
    sheets,_,trial = fake.context()
    def words(pages):
        return {p:[w for _,_,a in pages[p] for w in a] for p in sorted(sheets)}
    def report(name,space,seed,pages):
        vals = even.scores(pages,200)
        kept = defaultdict(list)
        for group,x in vals.items():
            if len({sheets[p] for p in group})==1:
                kept[sheets[group[0]]].append(x)
        assert sorted(map(len,kept.values()))==[1,1,4,4]
        scores = {s:mean(a) for s,a in sorted(kept.items())}
        best = max(scores,key=scores.get)
        other = mean(v for s,v in scores.items() if s!=best)
        one = max(max(a) for a in kept.values())
        small = max(v for s,v in scores.items() if len(kept[s])==1)
        return [name,space,seed,best,*[round(x,7) for x in
                (*scores.values(),scores[best],scores[best]-other,one,small)]]
    for name,space,pages,_,_ in fake.sites.sources():
        yield report(name,space,0,words(pages))
    real = words(trial(("Book",0)))
    for seed in range(686000,686099):
        yield report("Mixed","Closed",seed,even.mix(real,seed))
    def run(job):
        name,seed = job
        return report(name,"Closed",seed,words(trial(job)))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,[(name,688000+100*j) for j in range(32) for name in ("Shared","Separate")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-whole.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed best t1 t2 t5 t6 high lead trio small".split())
        wr.writerows(data)
    for r in data[:6]:
        print(*r)
    for mode in ["Mixed","Shared","Separate"]:
        subset = [r for r in data if r[0]==mode]
        print(mode,len(subset),[sum(r[i]>=data[0][i] for r in subset) for i in (5,8,9,10,11)],
              sum(r[8]>=data[0][8] and r[9]>=data[0][9] for r in subset),
              [mean(r[i] for r in subset) for i in (5,8,9)])
