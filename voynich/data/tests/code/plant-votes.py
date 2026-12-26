"""Give each page or sheet one vote in the short-word comparison."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

base = importlib.import_module("plant-extremes")
around = base.around


def score(name,space,seed,data,lines,page,sheet,early):
    rng = np.random.default_rng(595000+seed)
    ls = sorted(lines)
    counts = np.array([[a<=2,sum(x<=2 for x in b),len(b)] for a,b in (data[l] for l in ls)])
    observed,tiny,n = counts.T
    total = tiny+observed
    probability = total/(n+1)
    picked = rng.random((9999,len(ls)))<probability
    switched = np.vstack([observed,picked])
    diff = 100*(switched-(total-switched)/n)
    pg = [page[l] for l in ls]
    pages = sorted(set(pg))
    by = np.stack([diff[:,np.array(pg)==p].mean(1) for p in pages],axis=1)
    folds = sorted({sheet[p] for p in pages})
    b = np.stack([by[:,[sheet[p]==s for p in pages]].mean(1) for s in folds],axis=1)
    for label,values in [("Page",by),("Sheet",b),("Early",by[:,[p in early for p in pages]]),
                         ("Late",by[:,[p not in early for p in pages]])]:
        v = values.mean(1)
        others = (values[0].sum()-values[0])/(values.shape[1]-1)
        yield [name,space,seed,label,values.shape[1],sum(values[0]>1e-9),sum(values[0]<-1e-9),
               v[0],min(others),max(others),sum(v[1:]>=v[0]-1e-9)]


def rows():
    t,w,_ = around.tiny.context()
    pages = [p[0] for p in t["pages"][2:]]
    sheet = {p[0]:p[1] for p in t["pages"][2:]}
    gaps = around.check.marks(t,w)
    real = around.layouts(t,gaps,0)
    positions = {l:(p[0],g[0],n) for p,ls in zip(real["pages"][2:],real["lines"][2:],strict=True)
                 for n,_,_,g,l in ls if len(g)==1}
    page = {l:v[0] for l,v in positions.items()}
    versions = {(name,split):base.compare({l:v for l,v in src.items() if l in positions})
                for name,split,src in base.copies(set(pages))}
    same = set.intersection(*(set(x) for x in versions.values()))
    assert len(same)==230
    args = same,page,sheet,set(pages[:39])
    for (name,split),out in versions.items():
        yield from score(name,"Split" if split else "Join",0,out,*args)

    def one(seed):
        words = around.warm.generate(real,seed,"",w,around.tiny.size.node)
        data = {}
        for l,(p,j,n) in positions.items():
            ws = [words.get((p,l,i),"?") for i in range(n)]
            data[l] = ws[:j],ws[j:]
        return list(score("Made","Join",seed,base.compare(data),*args))

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(one,range(590000,590012)):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-votes.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source space seed vote n higher lower points least most high".split())
        for row in data:
            line = [round(float(v),6) if isinstance(v,float) else v for v in row]
            wr.writerow(line)
            if not row[2]:
                print(*line)
    for label in ["Page","Sheet","Early","Late"]:
        v = [r[7] for r in data if r[2] and r[3]==label]
        print(label,min(v),np.mean(v),max(v))
