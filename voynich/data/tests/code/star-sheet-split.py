"""Compare endings under every split of eight intact folded sheets."""
import csv
from fractions import Fraction
import importlib
from itertools import combinations
from statistics import mean

import grid

prior = importlib.import_module("star-bath-stems")


def compare(a,b,omit):
    gaps,weights = [],[]
    for word in sorted((a.keys()&b.keys())-{omit}):
        n,m = sum(a[word]),sum(b[word])
        gaps.append(Fraction(a[word][0],n)-Fraction(b[word][0],m))
        weights.append(Fraction(n*m,n+m))
    score = sum(x*y for x,y in zip(gaps,weights,strict=True))/sum(weights)
    return len(gaps),score,mean(gaps)


def rows():
    t,_,_ = prior.once.sites.other.around.warm.long.layout()
    sheets = {p[0]:p[1] for p in t["pages"] if p[2]=="B"}
    samples = {(label,source,space):pages for label,source,space,mode,pages in prior.once.samples() if mode=="Plain"}
    for label,source,space in samples:
        if label!="Baths":
            continue
        baths,stars = [samples[k,source,space] for k in ("Baths","Stars")]
        left = {sheets[p] for p in baths if p in sheets}
        right = {sheets[p] for p in stars if p in sheets}
        assert len(left)==len(right)==4 and not left&right
        names = frozenset(left|right)
        pages = {p:v for p,v in (baths|stars).items() if p in sheets}
        def pool(group):
            return prior.choices({p:v for p,v in pages.items() if sheets[p] in group},None,sheets)
        allwords = pool(names)
        top = min(allwords,key=lambda x:(-sum(allwords[x]),x))
        sets = {frozenset(g):pool(g) for g in combinations(sorted(names),4)}
        for omit in ("-",top):
            scores = {g:compare(a,sets[names-g],omit) for g,a in sets.items()}
            assert len(scores)==70
            target = scores[frozenset(left)]
            for group,(count,score,equal) in scores.items():
                assert scores[names-group]==(count,-score,-equal)
                yield [source,space,omit," ".join(sorted(group)),int(group==left),count,
                       round(float(100*score),6),round(float(100*equal),6),
                       int(abs(score)>=abs(target[1])),int(abs(equal)>=abs(target[2]))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-sheet-split.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces omit sheets book common weighted equal tail other".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[4]:
            sub = [s for s in data if s[:3]==r[:3]]
            print(*r[:8],sum(s[-2] for s in sub),sum(s[-1] for s in sub))
