"""Give every beginning attested with both endings equal influence."""
from collections import Counter,defaultdict
import csv
import importlib

import grid
import numpy as np

once = importlib.import_module("star-ee-once")


def compare(words,n=9999):
    begins = sorted(w[:-1] for w in words if w.endswith("eey") and w[:-1]+"dy" in words
                    and w.index("ee")==len(w)-3)
    a = np.array([words[w+"y"] for w in begins])
    b = np.array([words[w+"dy"] for w in begins])
    t = np.array([once.flag(w)[0] for w in begins])
    rate = b/(a+b)
    def gap(use):
        def average(mask):
            return b[mask].sum()/(b[mask]+a[mask]).sum()
        return 100*(average(t&use)-average(~t&use))
    real = gap(np.ones(len(t),dtype=bool))
    diff = 100*(rate[t].mean()-rate[~t].mean())
    trials = []
    for bands in (False,True):
        rng = np.random.default_rng(743000)
        groups = defaultdict(list)
        for i,k in enumerate(a+b):
            groups[sum(k>=j for j in (5,10,20)) if bands else 0].append(i)
        sample = np.zeros((n,len(t)),dtype=bool)
        mean = 0
        for slots in groups.values():
            sample[:,slots] = rng.permuted(np.tile(t[slots],(n,1)),axis=1)
            mean += rate[slots].mean()*t[slots].sum()
        assert (sample.sum(axis=1)==t.sum()).all()
        draws = (sample*rate).sum(axis=1)
        trials.append(int(np.sum(abs(draws-mean)>=abs(rate[t].sum()-mean)-1e-12)))
    for j,w in enumerate(begins):
        yield [w,"Tall" if t[j] else "Other",a[j],b[j],round(100*rate[j],7),
               round(real,7),round(gap(np.arange(len(t))!=j),7),round(diff,7),*trials]


def rows():
    ref = {(r["section"],r["source"],r["spaces"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-ee-endings.tsv")
           if r["unit"]=="Page" and r["rule"]=="Both" and r["words"]=="Omit" and r["mode"]=="Plain"}
    for section,source,space,mode,pages in once.samples():
        if mode!="Plain":
            continue
        words = Counter(w for rows in pages.values() for a in rows for w in a if not w.startswith("qo"))
        key = section,source,space
        scores = list(compare(words))
        assert len(scores)*2==int(ref[key]["spellings"])
        assert abs(scores[0][5]-float(ref[key]["gap"]))<0.00001
        for r in scores:
            yield [*key,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-ee-votes.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section source spaces prefix group short long rate gap left equal free band".split())
        wr.writerows(data)
    print(len(data))
    for key in sorted({tuple(r[:3]) for r in data}):
        rows = [r for r in data if tuple(r[:3])==key]
        print(len(rows),*min(rows,key=lambda r:r[9]))
