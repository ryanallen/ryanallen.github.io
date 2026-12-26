"""Pick which drawing has a leaf feature from letter rates on other sheets."""
from collections import Counter
import csv
import importlib
import numpy as np
import grid

apart = importlib.import_module("plant-letter-apart")
search = importlib.import_module("plant-leaf-search")


def features(pages):
    data = [ws[-36:] for ws in pages.values()]
    assert min(map(len,data))==36
    c = Counter(w for ws in data for w in ws)
    for label in ("All","Repeated"):
        x = np.array([np.mean([[ch in w for ch in apart.letters] for w in ws
                               if label=="All" or c[w]>1],axis=0) for ws in data])
        assert np.isfinite(x).all()
        yield label,x
    yield "Words",np.log([[len(ws)] for ws in pages.values()])
    yield "Length",np.array([[np.mean(list(map(len,ws)))] for ws in data])


def predict(groups,x,y):
    out,pairs = [],0
    for g in groups:
        z = y[:,g]
        if z[0].min()==z[0].max():
            continue
        train = sorted(set(range(len(x)))-set(g))
        a = y[:,train]
        assert (a.sum(axis=1)>0).all() and ((1-a).sum(axis=1)>0).all()
        delta = a@x[train]/a.sum(axis=1,keepdims=True)-(1-a)@x[train]/(1-a).sum(axis=1,keepdims=True)
        values = delta@x[g].T
        diff = values[:,:,None]-values[:,None,:]
        hit = z[:,:,None]*(1-z[:,None,:])
        pairs += int(hit[0].sum())
        out.append(50+50*(hit*np.sign(diff.round(10))).sum(axis=(1,2))/hit.sum(axis=(1,2)))
    return len(out),pairs,np.mean(out,axis=0)


def rows():
    _,_,_,plants = apart.edge.layout()
    for src,seed,pages,names in apart.cases(range(819000,820200,100)):
        g,labels = apart.edge.groups(names,plants)
        groups = [[list(pages).index(p) for p in ps] for ps in g.values()]
        x = search.features(pages,plants,labels)
        assert list(x.sum(axis=0))==[41,8,5]
        y = x[None,:,:] if seed else x[search.shuffles(len(pages),groups)]
        tests = [(label,trait,*predict(groups,v,y[:,:,j])) for label,v in features(pages)
                 for j,trait in enumerate(search.traits)]
        high = np.max([r[-1] for r in tests],axis=0)
        for label,trait,n,pairs,s in tests:
            yield [src,seed,label,trait,n,pairs,round(s[0],6),len(s)-1,
                   int((s[1:]>=s[0]-1e-9).sum()),int((high[1:]>=s[0]-1e-9).sum())]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-pictures.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial rule trait sheets pairs right mixes same best".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and (r[0]=="ZL" or r[6]==max(t[6] for t in data if t[0]==r[0])):
            print(*r,len({(t[0],t[1]) for t in data if t[1] and t[6]>=r[6]}))
