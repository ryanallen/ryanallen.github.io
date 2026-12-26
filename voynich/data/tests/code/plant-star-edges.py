"""Measure which shared-pair hits can change when edge letters stay fixed."""
from collections import defaultdict
import csv
import importlib
import numpy as np
import grid

fake = importlib.import_module("plant-star-fake-lines")
way = fake.way
agree = fake.agree


def constrain(pool,rule):
    for ws,positions,groups in pool:
        keep = []
        for g in groups:
            split = defaultdict(list)
            for i in g:
                if i==len(ws)-1:
                    continue
                w = ws[i]
                split[w[0] if rule in ("Start","Both") else "",w[-1] if rule in ("End","Both") else ""].append(i)
            keep.extend(v for v in split.values() if len(set(ws[i] for i in v))>1)
        yield ws,positions,keep


def check(words,pool,n=499):
    vocab = sorted({w for ws,_,_ in pool for w in ws})
    ix = {w:i for i,w in enumerate(vocab)}
    accepted = np.zeros((len(ix),len(ix)),bool)
    for a,b in words:
        if a in ix and b in ix:
            accepted[ix[a],ix[b]] = True
    rng = np.random.default_rng(856)
    total = np.zeros(n+1,int)
    movable = varies = active = 0
    for ws,positions,groups in pool:
        if not groups:
            total += any((ws[j],ws[j+1]) in words for j in positions)
            continue
        movable += 1
        arr = np.tile(np.asarray([ix[w] for w in ws]),(n+1,1))
        for g in groups:
            arr[1:,g] = arr[0,g][rng.random((n,len(g))).argsort(axis=1)]
        j = np.array(positions)
        hits = accepted[arr[:,j],arr[:,j+1]].any(axis=1)
        total += hits
        if np.any(hits!=hits[0]):
            varies += 1
            active += int(hits[0])
    assert total[0]==len(way.lines(set(words),agree.sample(pool,None)))
    return [len(pool),movable,varies,int(total[0]),active,round(float(total[1:].mean()),4),
            int((total[1:]>=total[0]).sum())]


def rows():
    data,groups = agree.prior.readings()
    for kind in ("Agree","IT"):
        pools = [agree.prepare(data,ps,kind=="Agree")[0] for ps in groups]
        for s,src in enumerate(("Plants","Stars")):
            words = agree.sample(pools[s],None)
            for rule in ("Usual","Start","End","Both"):
                yield [kind,src,rule,*check(words,list(constrain(pools[1-s],rule)))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-edges.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("group source rule lines movable changed hits active expected high".split())
        wr.writerows(data)
    for r in data:
        print(*r)
