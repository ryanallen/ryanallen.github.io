"""Keep the same word lists across the readings and the three copying weights."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

last = importlib.import_module("star-one-back")
groups = importlib.import_module("star-by-use")


def lists(pages,sheets):
    freq = Counter(w for p in sheets for _,_,a in pages[p] for w in a)
    bands = {}
    for lo,hi in groups.bins[:-1]:
        label = str(lo)+"-"+str(hi) if hi else "100+"
        bands[label] = {w for w,n in freq.items() if n>=lo and (hi is None or n<=hi)}
    assert len(bands["100+"])==3
    return bands


def measure(pages,sheets,bands):
    words,seen,hits,expected = Counter(),Counter(),Counter(),Counter()
    for p in sorted(sheets):
        lines = [a for _,_,a in pages[p]]
        c = Counter(w for a in lines for w in a)
        n = sum(c.values())
        words.update(c)
        for a in lines:
            seen.update(a[:-1])
            hits.update(x for x,y in zip(a,a[1:]) if x==y)
        for w,k in c.items():
            expected[w] += (n-len(lines))*k*(k-1)/(n*(n-1))
    extras = set(words)-set.union(*bands.values())
    groups_here = {**bands,"Other":extras,**{w:{w} for w in sorted(bands["100+"])}}
    for label,which in groups_here.items():
        n = sum(words[w] for w in which)
        places = sum(seen[w] for w in which)
        actual = sum(hits[w] for w in which)
        chance = sum(expected[w] for w in sorted(which))
        yield [label,n,places,actual,round(chance,7),round(actual-chance,7),
               round(1000*actual/places,6) if places else -1]


def rows():
    sheets,trial = last.borrow.context(last.code)
    bands = lists(trial((0,0)),sheets)
    print(sorted(bands["100+"]))
    for name,space,pages,_,_ in groups.fake.sites.sources():
        for r in measure(pages,sheets,bands):
            yield [name,space,0,*r]
    def run(job):
        return [[str(job[0]),"Closed",job[1],*r] for r in measure(trial(job),sheets,bands)]
    with ThreadPoolExecutor(3) as pool:
        for group in pool.map(run,[(rule,684000+100*j) for j in range(16) for rule in (1,1.5,2)]):
            yield from group


if __name__=="__main__":
    data = list(rows())
    ref = list(grid.read_tsv(grid.ROOT/"meaning/star-one-back.tsv"))
    for i,r in enumerate(ref[1:]):
        at = 60+10*i
        assert int(r["doubles"])==sum(row[6] for row in data[at:at+7])
    with (grid.ROOT/"meaning/star-fixed-words.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed group uses positions doubles expected extra rate".split())
        wr.writerows(data)
    print(len(data))
    for j,r in enumerate(data[:10]):
        print(r[3],[(s[4],s[6],round(s[-1],2)) for s in data[j:60:20]])
        print([[round(mean(s[k] for s in data[60+10*i+j::30] if s[-1]>=0),3) for k in (4,6,9)] for i in range(3)])
