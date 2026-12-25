"""Account for the unequal chances of each disputed two-letter ending.

    python tools/rs-search.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
from fractions import Fraction
import importlib
from math import comb
import random
import grid

places = importlib.import_module("rs-places")
near = importlib.import_module("labels-near")


def tails(blocks,marked,ending):
    dist = Counter({0:1})
    for key,k in marked.items():
        n = len(blocks[key])
        m = blocks[key].count(ending)
        part = Counter({j:comb(m,j)*comb(n-m,k-j) for j in range(min(m,k)+1)})
        assert sum(part.values())==comb(n,k)
        dist = near.combine(dist,part)
    return [Fraction(sum(n for j,n in dist.items() if j>=i),sum(dist.values())) for i in range(max(dist)+1)]


def test(data,rng,label):
    blocks = defaultdict(list)
    marked,observed = Counter(),Counter()
    for p,k,i,h,a,b,c in data:
        key = p,a[-1]
        blocks[key].append(a[-2:])
        if a!=b==c:
            marked[key] += 1
            observed[a[-2:]] += 1
    ends = sorted({w for v in blocks.values() for w in v})
    pval = {w:tails(blocks,marked,w) for w in ends}
    rank = lambda counts:min((pval[w][v],w) for w,v in counts.items())
    chance,leader = rank(observed)
    wins = 0
    for i in range(20000):
        trial = Counter(v for k,n in marked.items() for v in rng.sample(blocks[k],n))
        wins += rank(trial)[0]<=chance
    return [label,len(data),len(ends),sum(marked.values()),leader,observed[leader],
            f"{float(chance)*100:.4f}",wins,f"{100*wins/20000:.3f}"]


def main():
    assert tails({1:["ar","ar","or"]},{1:2},"ar")==[1,1,Fraction(1,3)]
    data = list(places.locations())
    rng = random.Random(234)
    rows = [test(data,rng,"All comparisons"),
            test([r for r in data if r[0]!="f89r2"],rng,"Leave out f89r2"),
            test([r for r in data if r[0]!="f50r"],rng,"Leave out f50r")]
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/rs-search.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("scope words kinds marked pair hits alone trials all".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
