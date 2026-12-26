"""Compare the best leaf prediction by its rank under drawing exchanges."""
import csv
import importlib
import numpy as np
import grid

prior = importlib.import_module("plant-letter-pictures")
apart = prior.apart
search = prior.search


def rank(v):
    return len(v)-np.searchsorted(np.sort(v),v,side="left")


def score(pages,names,plants):
    g,labels = apart.edge.groups(names,plants)
    groups = [[list(pages).index(p) for p in ps] for ps in g.values()]
    x = search.features(pages,plants,labels)
    y = x[search.shuffles(len(pages),groups)]
    keys,scores,ranks = [],[],[]
    for label,v in prior.features(pages):
        for j,trait in enumerate(search.traits):
            _,_,s = prior.predict(groups,v,y[:,:,j])
            keys.append([label,trait])
            scores.append(s[0])
            ranks.append(rank(s.round(7)))
    _,v = next(prior.features(pages))
    drops = []
    for group in groups:
        keep = [i for i in range(len(pages)) if i not in group]
        rest = [[keep.index(i) for i in sub] for sub in groups if sub!=group]
        drops.append(prior.predict(rest,v[keep],y[:1,keep,0])[2][0])
    return keys,scores,np.array(ranks),min(drops),max(drops)


def report(src,seed,keys,scores,ranks,lo,hi):
    best = ranks.min(axis=0)
    for i,(label,trait) in enumerate(keys):
        yield [src,seed,label,trait,round(scores[i],6),int(ranks[i,0]),int((best<=ranks[i,0]).sum()),
               round(lo,6),round(hi,6)]


def rows():
    _,_,_,plants = apart.edge.layout()
    copies = []
    for src,seed,pages,names in apart.cases(range(819000,820200,100)):
        keys,scores,ranks,lo,hi = score(pages,names,plants)
        yield from report(src,seed,keys,scores,ranks,lo,hi)
        if not seed:
            copies.append((list(pages),scores,ranks,lo,hi))
        if len(copies)==3:
            assert copies[0][0]==copies[1][0]==copies[2][0]
            _,values,tables,l,h = zip(*copies)
            yield from report("Together",0,keys,np.min(values,axis=0),np.max(tables,axis=0),min(l),max(h))
            copies.clear()


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-ranks.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial rule trait right rank best low high".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and (r[5]==min(t[5] for t in data if t[0]==r[0]) or r[2:4]==["All","Smooth"]):
            print(*r,len({(t[0],t[1]) for t in data if t[1] and t[5]<=r[5]}))
