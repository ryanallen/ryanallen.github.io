"""Find the sheet with the fewest extra lines matching the other sheets."""
from statistics import mean
from collections import defaultdict
import csv
import importlib
import numpy as np
import grid
import texts_all

prior = importlib.import_module("plant-star-leave")
fake = prior.fake


def score(pages,sheets,n=320):
    rows = []
    bysheet = defaultdict(list)
    for i,(p,lines) in enumerate(pages.items()):
        s = sheets[p]
        ref = [ws for q,part in pages.items() if sheets[q]!=s for ws in part]
        a,b = fake.pools([ref,prior.inside.books.take(lines,n)])
        words = fake.agree.sample(a,None)
        vals = fake.evaluate(words,b,199,np.random.default_rng(863+i))
        bysheet[s].append(vals[-2])
        rows.append([s,p,len(words),*vals])
    averages = {s:mean(arr) for s,arr in bysheet.items()}
    for r in rows:
        s = r[0]
        gap = mean(v for k,v in averages.items() if k!=s)-averages[s]
        yield [*r,round(averages[s],5),round(gap,5)]


def rows():
    sheets = {r["page"]:r["sheet"] for r in texts_all.R}
    for src,num,pages in prior.writer.samples(range(870000,873200,100)):
        for row in score(pages,sheets):
            yield [src,num,*row]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-sheet.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run sheet page pairs lines hits expected extra high average gap".split())
        wr.writerows(data)
    high = {}
    for r in data:
        if r[1]:
            high[r[1]] = max(high.get(r[1],0),r[-1])
    shown = set()
    for r in data:
        if not r[1] and (r[0],r[2]) not in shown:
            print(*r[:3],*r[-2:],sum(x>=r[-1] for x in high.values()))
            shown.add((r[0],r[2]))
