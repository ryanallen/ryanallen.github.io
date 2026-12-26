"""Exact overlap limits for leaf features with fixed word counts per sheet."""
from collections import Counter
import csv
import importlib
from math import comb,sqrt
import grid

test = importlib.import_module("plant-leaf-search")


def overlap(stats):
    d = Counter({0:1})
    for n,m,w in stats:
        new = Counter()
        for i in range(max(0,w+m-n),min(m,w)+1):
            ways = comb(m,i)*comb(n-m,w-i)
            for h,c in d.items():
                new[h+i] += c*ways
        assert sum(new.values())==comb(n,w)*sum(d.values())
        d = new
    return d


def rows():
    src,pages,names,plants,g = next(test.size.sample())
    assert src=="ZL"
    _,labels = test.edge.groups(names,plants)
    x = test.features(pages,plants,labels)
    words = test.choices(pages)
    groups = [[list(pages).index(p) for p in ps] for ps in g.values()]
    scores,hits,expected,seen = test.search(pages,words,x,groups,test.shuffles(len(pages),groups))
    best = scores[1:].max(axis=(1,2))
    for i,trait in enumerate(test.traits):
        for j,word in enumerate(words):
            stats = []
            room = []
            for sheet,ps in g.items():
                marked = {p for p in ps if x[list(pages).index(p),i]}
                found = {p for p in ps if word in pages[p]}
                stats.append((len(ps),len(marked),len(found)))
                if len(marked&found)<min(len(marked),len(found)):
                    room.append(sheet)
            d = overlap(stats)
            n = sum(d.values())
            avg = sum(k*v for k,v in d.items())/n
            sd = sqrt(sum((k-avg)**2*v for k,v in d.items())/n)
            actual = int(hits[i,j])
            top = sum(min(m,w) for _,m,w in stats)
            assert top==max(d) and actual in d and abs(avg-expected[i,j])<1e-9
            tail = sum(v for k,v in d.items() if k>=actual)
            ceiling = round((top-avg)/sd,9) if sd else float("-inf")
            observed = round((actual-avg)/sd,9) if sd else float("-inf")
            assert abs(observed-scores[0,i,j])<1e-8 if sd else scores[0,i,j]<0
            count = int((best>=ceiling).sum())
            yield [trait,word,int(seen[j]),actual,top,round(avg,5),str(tail),str(n),
                   " ".join(room) or "-",count,int(count<250)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-leaf-limits.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("feature word pages actual top average tail ways room mixed pass".split())
        wr.writerows(data)
    for trait in test.traits:
        sub = [r for r in data if r[0]==trait]
        print(trait,len(sub),sum(r[-1] for r in sub),sum(r[3]==r[4] for r in sub))
        print(*next(r for r in sub if r[1]=="cheor"))
