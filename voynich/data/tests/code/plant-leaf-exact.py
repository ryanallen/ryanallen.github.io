"""Rank word and leaf pairs by their exact within-sheet chance."""
import csv
import importlib
from fractions import Fraction
import numpy as np
import grid

limits = importlib.import_module("plant-leaf-limits")
test = limits.test
edge = test.edge


def scores(pages,x,groups,order=None):
    words = test.choices(pages)[:35]
    assert len(words)==35
    y = np.array([[w in ws for w in words] for ws in pages.values()],int)
    z = x[None,:,:] if order is None else x[order]
    hits = (z.transpose(0,2,1) @ y).astype(int)
    table = {}
    tails = set()
    for i in range(3):
        for j in range(len(words)):
            d = limits.overlap([(len(g),int(x[g,i].sum()),int(y[g,j].sum())) for g in groups])
            total = sum(d.values())
            exact = {a:Fraction(sum(v for b,v in d.items() if b>=a),total) for a in d}
            table[i,j] = exact
            tails.update(exact.values())
    values = sorted(tails)
    index = {v:k for k,v in enumerate(values)}
    ranks = np.full(hits.shape,-1,int)
    lowest = {}
    for (i,j),lookup in table.items():
        code = np.full(max(lookup)+1,-1,int)
        for a,v in lookup.items():
            code[a] = index[v]
        ranks[:,i,j] = code[hits[:,i,j]]
        lowest[i,j] = index[min(lookup.values())]
    assert ranks.min()>=0
    best = ranks.min(axis=(1,2))
    i,j = np.unravel_index(ranks[0].argmin(),ranks[0].shape)
    score = values[best[0]]
    stats = ["-"]*4
    if order is not None:
        top = best[1:]
        stats = [str(int((top<=best[0]).sum()))]+[
            str(sum((top<=v).sum()<250 for (a,b),v in lowest.items() if a==k)) for k in range(3)]
    return [words[j],test.traits[i],hits[0,i,j],int((ranks[0]==best[0]).sum()),
            str(score.numerator),str(score.denominator),round(float(score),10),*stats],score


def rows():
    t,w,names,plants = edge.layout()
    sheets,labels = edge.groups(names,plants)
    real = edge.words(w,labels)
    x = test.features(real,plants,labels)
    groups = [[list(real).index(p) for p in ps] for ps in sheets.values()]
    order = test.shuffles(len(real),groups)
    book,target = scores(real,x,groups,order)
    yield ["Book",0,*book,"-"]
    for seed in range(776000,779200,100):
        pages = edge.words(edge.warm.generate(t,seed,"Usual",w,edge.made.code),labels)
        result,value = scores(pages,x,groups)
        yield ["Fake",seed,*result,str(int(value<=target))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-leaf-exact.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial word feature hits tied numerator denominator chance mixed smooth large very beat".split())
        wr.writerows(data)
    print(*data[0],sum(int(r[-1]) for r in data[1:]))
