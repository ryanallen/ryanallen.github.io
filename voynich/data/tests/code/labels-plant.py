"""How often can a few planted labels escape the same-page test?

    python tools/labels-plant.py sources/corpora
"""
from collections import Counter
import csv
import importlib
from itertools import permutations
import random
from statistics import mean

near = importlib.import_module("labels-near")
TRIALS = 1000
SIZES = (0,1,2,4,8,20)


def check():
    for a in ([[1,2],[0,3]], [[2,1,3],[1,1,2],[2,0,2]]):
        brute = Counter(sum(a[i][j] for i,j in enumerate(order)) for order in permutations(range(len(a))))
        assert near.exact(a)==brute


def plant(rng,words,labels):
    x = rng.choice(sorted(labels))
    gap = min(abs(len(w)-len(x)) for w in words)
    i = rng.choice([j for j,w in enumerate(words) if abs(len(w)-len(x))==gap])
    before = x in words
    words[i] = x
    return int(before),int(gap>0)


def main():
    check()
    rng = random.Random(212)
    groups,text,labels = near.sample()
    pages = [p for group in groups.values() for p in group]
    assert len(pages)==max(SIZES)
    out = {n:[] for n in SIZES}
    observed = list(near.score(groups,text,labels))[-1][3]
    for trial in range(TRIALS):
        body,piles = near.pretend(groups,text,labels,0,rng)
        order = rng.sample(pages,len(pages))
        before = changed = last = 0
        for n in SIZES:
            for p in order[last:n]:
                b,c = plant(rng,body[p],piles[p])
                before += b
                changed += c
            last = n
            _,_,m,hits,other,hist = list(near.score(groups,body,piles))[-1]
            assert m==256
            tied = sum(v for k,v in hist.items() if k>=hits)
            out[n].append((hits,other,hits<=observed,20*tied<=sum(hist.values()),before,changed))
    rows = []
    for n,cases in out.items():
        hits,other,low,found,prior,resize = zip(*cases)
        rows.append([n,len(cases),f"{mean(hits):.3f}",f"{mean(other):.3f}",
                     sum(low),sum(found),sum(prior),sum(resize)])
    print(*rows,sep="\n")
    with (near.grid.ROOT/"meaning/labels-plant.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pages trials hits other low flags present diff".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
