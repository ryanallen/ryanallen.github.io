"""Within each sheet, how often does the leading contributor recur on one page?"""
from collections import Counter,defaultdict
import csv
import importlib
import numpy as np
import grid

study = importlib.import_module("plant-sheet-words")


def rows():
    rng = np.random.default_rng(797)
    for src,seed,pages,names in study.pairs.prior.inputs():
        omit,words,allv,_,_ = study.contributions(pages,names)
        gap = allv[:5].mean(axis=0)-allv[-5:].mean(axis=0)
        col = gap.argmax()
        word = words[col]
        sheets = defaultdict(list)
        for p,ws in pages.items():
            sq = Counter(w for w in ws if w!=omit)
            sheets[names[p]].append((sum(sq.values()),sq[word]))
        sims,base,actual = [],[],[]
        for name,items in sheets.items():
            lengths,counts = np.array(items).T
            n,k = lengths.sum(),counts.sum()
            def measure(v):
                return (10000*v*(v-1)/(lengths*(lengths-1))).mean(axis=-1)
            sim = measure(rng.multivariate_hypergeometric(lengths,k,size=4999))
            expected = 10000*k*(k-1)/(n*(n-1))
            obs = measure(counts)
            assert abs(obs-allv[len(base),col])<1e-8
            base.append(expected)
            actual.append(obs)
            sims.append(sim)
            if not seed:
                yield [src,seed,word,name,n,k,round(100*k/n,5),round(obs,6),round(expected,6),
                       round(obs-expected,6),int((sim>=obs-1e-9).sum())]
        for label,f in [("All",lambda v:v.mean(axis=0)),
                        ("Early minus late",lambda v:v[:5].mean(axis=0)-v[-5:].mean(axis=0))]:
            obs = f(np.array(actual))
            expected = f(np.array(base))
            sim = f(np.array(sims))
            yield [src,seed,word,label,"-","-","-",round(obs,6),round(expected,6),
                   round(obs-expected,6),int((sim>=obs-1e-9).sum())]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-sheet-chor.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial word sheet words uses share matches expected extra mixed".split())
        wr.writerows(data)
    for r in data:
        if r[3] in ("All","Early minus late") and not r[1]:
            print(*r,sum(t[9]>=r[9] for t in data if t[1] and t[3]==r[3]))
    print("ZL",[(r[3],r[5],round(r[9],2)) for r in data[:20]])
