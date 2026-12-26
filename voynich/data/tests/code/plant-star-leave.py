"""Compare a fixed word budget after dropping each star sheet in turn."""
import csv
import importlib
import numpy as np
import grid
import texts_all

inside = importlib.import_module("plant-star-inside")
writer = importlib.import_module("recipe-word-writer")
fake = inside.fake


def scores(lines,n=1800):
    assert sum(map(len,lines))>=2*n
    a = inside.books.take(lines,n)
    b = [ws[::-1] for ws in reversed(inside.books.take([ws[::-1] for ws in reversed(lines)],n))]
    parts = fake.pools([a,b])
    for j,side in enumerate(("First","Last")):
        source = fake.agree.sample(parts[j],None)
        target = parts[1-j]
        shared = len(source.keys() & fake.agree.sample(target,None).keys())
        yield [side,shared,*fake.evaluate(source,target,199,np.random.default_rng(862+j))]


def rows():
    sheets = {r["page"]:r["sheet"] for r in texts_all.R}
    for src,num,pages in writer.samples(range(867000,869400,100)):
        base = {}
        for omit in ("None","T1","T2","T5","T6"):
            lines = [ws for p,part in pages.items() if sheets[p]!=omit for ws in part]
            for r in scores(lines):
                base.setdefault(r[0],r[-2])
                yield [src,num,omit,*r,round(base[r[0]]-r[-2],5)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-leave.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run omit side shared lines hits expected extra high loss".split())
        wr.writerows(data)
    for side in ("First","Last"):
        worst = {}
        for r in data:
            if r[1] and r[3]==side:
                worst[r[1]] = max(worst.get(r[1],0),r[-1])
        for r in data:
            if not r[1] and r[3]==side:
                print(r[0],side,r[2],r[-3],r[-1],sum(v>=r[-1] for v in worst.values()))
