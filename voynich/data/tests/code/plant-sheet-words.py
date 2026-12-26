"""Find which words contribute to a difference in repeat rates on plant pages."""
from collections import Counter,defaultdict
import csv
import importlib
import numpy as np
import grid

pairs = importlib.import_module("plant-sheet-pairs")


def contributions(pages,names):
    totals = Counter(w for ws in pages.values() for w in ws)
    skip = min(totals,key=lambda w:(-totals[w],w))
    count = {p:Counter(w for w in ws if w!=skip) for p,ws in pages.items()}
    words = sorted({w for c in count.values() for w,n in c.items() if n>=2})
    sheets = defaultdict(list)
    for p in pages:
        sheets[names[p]].append(p)
    values = {}
    for p,c in count.items():
        n = sum(c.values())
        values[p] = np.array([10000*c[w]*(c[w]-1)/(n*(n-1)) for w in words])
    def side(letter):
        a = [[values[p] for p in ps if letter in p] for ps in sheets.values()]
        assert all(a)
        return np.stack([np.mean(v,axis=0) for v in a])
    return skip,words,side(""),side("r"),side("v")


def study(pages,names,full):
    skip,words,allv,front,back = contributions(pages,names)
    d = allv[:5].mean(axis=0)-allv[-5:].mean(axis=0)
    rank = np.argsort(-d,kind="stable")
    take = rank[:5]
    def show(indices):
        return " ".join(words[i] for i in indices)
    def opposite(order):
        def gap(v):
            return (v[order[:,:5]].sum(axis=1)-v[order[:,-5:]].sum(axis=1))/5
        a,b = gap(front),gap(back)
        def carry(x,y):
            ids = np.argsort(-np.round(x,10),axis=1,kind="stable")[:,:5]
            v = np.take_along_axis(y,ids,axis=1)
            assert np.all(np.take_along_axis(x,ids,axis=1)>0)
            return v.sum(axis=1),ids
        v,vi = carry(a,b)
        u,ui = carry(b,a)
        return (u+v)/2,vi,ui,v,u
    score,vi,ui,v,u = opposite(np.arange(20)[None,:])
    tail = "-"
    if full:
        order = np.random.default_rng(794).random((1999,20)).argsort(axis=1)
        mixed = np.concatenate([opposite(ix)[0] for ix in np.array_split(order,40)])
        tail = str(int((mixed>=score[0]-1e-9).sum()))
    return [skip,show(rank[:10]),show(rank[::-1][:5]),round(d.sum(),5),round(d[take].sum(),5),
            round(d.sum()-d[take].sum(),5),show(vi[0]),show(ui[0]),round(v[0],5),round(u[0],5),
            round(score[0],5),tail],[(words[k],round(d[k],3)) for k in rank[:10]]


if __name__=="__main__":
    data = []
    for src,seed,pages,names in pairs.prior.inputs():
        row,leaders = study(pages,names,not seed)
        data.append([src,seed,*row])
        if not seed:
            print(src,*row,leaders)
    with (grid.ROOT/"meaning/plant-sheet-words.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial omit early late gap five rest front back onback onfront average mixed".split())
        wr.writerows(data)
    print("fakes as high",sum(r[-2]>=data[0][-2] for r in data[3:]))
