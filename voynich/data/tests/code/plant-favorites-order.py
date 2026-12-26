"""Test for a drift in the frequency of favorite words as the writer learns."""
from collections import Counter,defaultdict
import csv
import importlib
from statistics import mean
import numpy as np
import grid

trial = importlib.import_module("plant-favorites-here")
edge = trial.edge


def inputs():
    for src,pages,names,*_ in trial.prior.ranks.prior.test.size.sample():
        yield src,0,pages,names
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    for seed in range(792000,793200,100):
        for rule in ("Usual","Both"):
            raw = edge.warm.generate(t,seed,rule,w,trial.code)
            yield rule,seed,edge.words(raw,labels),names


def rows():
    orders = np.random.default_rng(788).random((1999,20)).argsort(axis=1)
    for src,seed,pages,names in inputs():
        sheets = defaultdict(list)
        for p,words in pages.items():
            sheets[names[p]].append(words)
        assert len(sheets)==20
        values = []
        for group in sheets.values():
            count = Counter(w for page in group for w in page)
            n = sum(count.values())
            share = sum(sorted(count.values(),reverse=True)[1:12])
            repeat = sum(len(page)-len(set(page)) for page in group)
            values.append([100*share/n,100*repeat/n])
        for label,v in zip(("Favorites","Repeats"),np.array(values).T):
            start,end = v[:5].mean(),v[-5:].mean()
            step = np.abs(np.diff(v)).mean()
            shuffled = v[orders]
            change = shuffled[:,-5:].mean(axis=1)-shuffled[:,:5].mean(axis=1)
            mixed = np.abs(np.diff(shuffled,axis=1)).mean(axis=1)
            yield [src,seed,label,*[round(float(x),6) for x in
                   (start,end,end-start,step,mixed.mean())],
                   int((np.abs(change)>=abs(end-start)-1e-10).sum()),int((mixed<=step+1e-10).sum())]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-favorites-order.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial score start end gap step mixed changed close".split())
        wr.writerows(data)
    for r in data[:6]:
        print(*r)
    for rule in ("Usual","Both"):
        for k in ("Favorites","Repeats"):
            sub = [r for r in data if r[0]==rule and r[2]==k]
            print(rule,k,*[round(mean(col),3) for col in list(zip(*sub))[3:8]],
                  sum(r[5]>0 for r in sub),sum(r[8]<100 for r in sub))
