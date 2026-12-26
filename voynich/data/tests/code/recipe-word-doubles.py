"""Separate a repeated lead from matches on any other follower."""
import importlib
import csv
import numpy as np
import grid

sections = importlib.import_module("recipe-word-sections")
eight = sections.eight


def samples():
    yield from sections.samples()
    for kind,src,_,unit,words in eight.german.books():
        if unit=="Columns":
            yield kind,src,0,"Columns",words
    for path in sorted((grid.ROOT/"sources/corpora/corema").rglob("*.xml")):
        entries = [ws[:40] for ws,n in eight.recipes.recipes(path,True) if len(ws)>=40]
        if len(entries)>=60:
            yield "Recipe",path.stem,0,"First",entries[:60]


def measure(entries):
    x = np.asarray(entries)
    _,x = np.unique(x,return_inverse=True)
    x = x.reshape(60,40)
    i,j = np.asarray(eight.places(entries)).transpose(2,0,1)
    lead = x[i,j]
    a,b = np.triu_indices(8,1)
    rng = np.random.default_rng(842)
    shift = rng.integers(1,40,size=(499,60))
    across = np.random.default_rng(838).random((499,60)).argsort(axis=1)
    within = rng.random((499,60,39)).argsort(axis=2)
    real = x[i,j+1]
    for mode,following in (("Across",x[across[:,i],j+1]),
                           ("Within",x[i,1+within[:,i,j]]),
                           ("Step",x[i,(j+shift[:,i])%40])):
        after = np.concatenate((real[None,:,:],following))
        same = after[:,:,a]==after[:,:,b]
        doubles = (same & (after[:,:,a]==lead[:,a])).sum(axis=(1,2))
        other = same.sum(axis=(1,2))-doubles
        yield [mode,len(i)*28,*[v for z in (doubles,other,doubles+other)
            for v in (int(z[0]),round(float(z[1:].mean()),4),int((z[1:]>=z[0]).sum()))]]


if __name__=="__main__":
    data = [[kind,src,num,part,*r] for kind,src,num,part,entries in samples() for r in measure(entries)]
    with (grid.ROOT/"meaning/recipe-word-doubles.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind source run part rule pairs doubles base high other normal above total expected mixes".split())
        wr.writerows(data)
    for r in data:
        if r[0]=="Stars" and r[3]=="Last" or r[0]=="Plants" and not r[2] and r[4]=="Step":
            print(*r)
    for kind in ("Plants","Recipe","Prose","Verse"):
        sub = [r for r in data if r[0]==kind and r[4]=="Step" and (kind!="Plants" or r[2])]
        print(kind,len(sub),sum(r[11]<=24 for r in sub),sum(r[-1]<=24 for r in sub))
