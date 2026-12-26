"""Hold every familiar position on the line fixed before testing shared pairs."""
from itertools import chain
import csv
import importlib
import numpy as np
import grid
import texts_all

prior = importlib.import_module("plant-star-pages")
test = prior.test


def count(lines,known,pairs,rng,n=199):
    words = [[w for w in ws if w in known] for ws in lines]
    flat = list(chain.from_iterable(words))
    sizes = [len(ws) for ws in words]
    two = sum(k>=2 for k in sizes)
    diff = sum(len(set(ws))>=2 for ws in words)
    ix = {w:i for i,w in enumerate(sorted(set(flat)))}
    accepted = np.zeros((len(ix),len(ix)),bool)
    for x,y in pairs:
        if x in ix and y in ix:
            accepted[ix[x],ix[y]] = accepted[ix[y],ix[x]] = True
    x = np.array([ix[w] for w in flat],dtype=int)
    y = np.vstack((x,x[rng.random((n,len(x))).argsort(axis=1)]))
    total = np.zeros(n+1,int)
    i = 0
    for size in sizes:
        if size>=2:
            a,b = np.triu_indices(size,1)
            total += accepted[y[:,i+a],y[:,i+b]].any(axis=1)
        i += size
    return np.array([len(lines),len(flat),two,diff]),total


def measure(pages,sheets):
    names = sorted({sheets[p] for p in pages})
    by = {s:[p for p in pages if sheets[p]==s] for s in names}
    cuts = {p:test.prior.inside.books.take(lines,320) for p,lines in pages.items()}
    rng = np.random.default_rng(869)
    for s in names:
        sizes = np.zeros(4,int)
        total = np.zeros(200,int)
        for other in names:
            if s==other:
                continue
            lines = [ws for p in by[other][:3] for ws in cuts[p]]
            known = {w for ws in lines for w in ws if w.isalpha()}
            pairs = {(x,y) for ws in lines for x,y in zip(ws,ws[1:]) if x!=y and x in known and y in known}
            for p in by[s]:
                counts,scores = count(cuts[p],known,pairs,rng)
                sizes += counts
                total += scores
        trials = len(by[s])*320*3
        base = float(total[1:].mean())
        yield [s,trials,*map(int,sizes),int(total[0]),round(100*sizes[1]/trials,4),
               round(100*total[0]/sizes[3],4),round(base,4),round(100*(total[0]-base)/sizes[0],4),
               int((total[1:]<=total[0]).sum())]


def rows():
    with (grid.ROOT/"meaning/plant-star-chances.tsv").open(encoding="utf8") as f:
        check = {(r["source"],int(r["run"]),r["sheet"]):int(r["chances"]) for r in csv.DictReader(f,delimiter="\t")}
    sheets = {r["page"]:r["sheet"] for r in texts_all.R}
    for src,num,pages in test.prior.writer.samples(range(870000,873200,100)):
        for r in measure(pages,sheets):
            assert r[6]==check[src,num,r[0]]
            yield [src,num,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-known.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run sheet words lines known two distinct possible percent rate expected extra low".split())
        wr.writerows(data)
    for r in data[:12]:
        print(*r,*[len({q[1] for q in data if q[1] and q[j]<=r[j]}) for j in (-5,-4)])
