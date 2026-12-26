"""Check the leading page against the strongest fake page and a separate stretch."""
import importlib
import csv
import numpy as np
import grid
import texts_all

sheet = importlib.import_module("plant-star-sheet")
fake = sheet.fake


def rows():
    with (grid.ROOT/"meaning/plant-star-sheet.tsv").open(encoding="utf8") as f:
        prior = list(csv.DictReader(f,delimiter="\t"))
    names = {r["page"]:r["sheet"] for r in texts_all.R}
    p = "f116r"
    for src,num,pages in sheet.prior.writer.samples(range(870000,873200,100)):
        order = sorted([r for r in prior if r["source"]==src and int(r["run"])==num],
                       key=lambda r:-float(r["extra"]))
        assert len(order)==14 and sum(map(len,pages[p]))>=480
        earlier = [ws for q,lines in pages.items() if names[q]!=names[p] for ws in lines]
        tail = [ws[::-1] for ws in reversed(sheet.prior.inside.books.take([ws[::-1] for ws in reversed(pages[p])],160))]
        a,b = fake.pools([earlier,tail])
        x = fake.evaluate(fake.agree.sample(a,None),b,199,np.random.default_rng(865))
        rank = [r["page"] for r in order].index(p)
        yield [src,num,order[0]["page"],float(order[0]["extra"]),rank+1,float(order[rank]["extra"]),
               len(tail),sum(len(ws)<5 for ws in tail),*x]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-last.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run best highest rank first total short lines hits expected extra high".split())
        wr.writerows(data)
    for r in data[:3]:
        print(*r,sum(q[3]>=r[5] for q in data[3:]),sum(q[-2]>=r[-2] for q in data[3:]))
