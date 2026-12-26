"""Place one-use words with clues inside and outside each bath extract."""
from collections import Counter,defaultdict
from itertools import product
from statistics import mean
import csv
import importlib
import numpy as np
import grid

prior = importlib.import_module("plant-letter-second")
apart = prior.apart


def sheets(pages,names,background):
    total = Counter(w for ws in pages.values() for w in ws)
    freq = Counter(w for ws in background.values() for w in ws)
    vectors = {w:np.array([int(c in w) for c in apart.letters]) for w in set(total)|set(freq)}
    grouped = defaultdict(list)
    rare,common = {},{}
    for p,ws in pages.items():
        grouped[names[p]].append(p)
        refs,targets = background[p],ws
        rare[p] = [w for w in targets if total[w]==1]
        kept = [vectors[w] for w in refs if freq[w]>1 and total[w]!=1]
        common[p] = (sum(kept),len(kept))
    for key,ps in grouped.items():
        assert [p[-1] for p in ps]==list("rvrv")
        swap = dict(zip(ps,ps[2:]+ps[:2]))
        avg = []
        for flip in [False,True]:
            scores = []
            for p,q in product(ps[:2],ps[2:]):
                a,m = common[p]
                b,n = common[q]
                if not m*n:
                    continue
                d = a*n-b*m
                pairs = [(u,v) for u in rare[swap[p] if flip else p] for v in rare[swap[q] if flip else q]
                         if len(u)==len(v)]
                if pairs:
                    x = np.array([vectors[u]-vectors[v] for u,v in pairs])
                    scores.append(50+50*np.sign(x@d).mean())
            if scores:
                avg.append(mean(scores))
        if len(avg)==2:
            yield key,avg


def rows():
    for src,seed,pages,names in prior.cases("biological",range(829000,831400,100)):
        assert min(map(len,pages.values()))>=144
        runs = [{p:ws[-144:][i:i+36] for p,ws in pages.items()} for i in range(0,144,36)]
        for label in ("Inside","Outside"):
            allscores = []
            for i,sub in enumerate(runs):
                bg = sub if label=="Inside" else {p:[w for j,seg in enumerate(runs) if j!=i for w in seg[p]] for p in pages}
                data = dict(sheets(sub,names,bg))
                assert len(data)==4
                if label=="Inside":
                    assert data==dict(apart.sheets(sub,names,0))
                allscores.append(data)
                yield [src,seed,label,str(i+1),*apart.score(data)]
            combined = {s:np.mean([v[s] for v in allscores],axis=0) for s in allscores[0]}
            yield [src,seed,label,"All",*apart.score(combined)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/bath-letter-home.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial test part sheets right mixed low high wins ways matches".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and (r[0]=="ZL" or r[3]=="All"):
            sims = [t[5] for t in data if t[1] and t[2:4]==r[2:4]]
            print(*r,round(mean(sims),4),sum(t>=r[5] for t in sims))
