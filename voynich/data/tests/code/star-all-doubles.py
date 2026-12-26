"""Compare all repeated neighbors on star pages, letting any spelling win."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random
from statistics import mean

import grid

fake = importlib.import_module("star-sheet-fake")
target = fake.sites.word


def measure(pages,sheets,seed=0):
    rng = random.Random(seed)
    expected,words,hits = Counter(),Counter(),Counter()
    for p in sorted(sheets):
        lines = [a for l,i,a in pages[p]]
        items = [u for a in lines for u in a]
        counts = Counter(items)
        words.update(counts)
        n = len(items)
        places = n-len(lines)
        for u,k in counts.items():
            if k>=2:
                expected[u] += places*k*(k-1)/(n*(n-1))
        if seed:
            rng.shuffle(items)
        at = 0
        for a in lines:
            line = items[at:at+len(a)]
            at += len(a)
            hits.update(x for x,y in zip(line,line[1:]) if x==y)
        assert at==n
    def best(score):
        return min(words,key=lambda u:(-score(u),u))
    popular = best(lambda u:words[u])
    leader = best(lambda u:hits[u])
    excess = best(lambda u:hits[u]-expected[u])
    total = sum(hits.values())
    return [total,len(hits),leader,hits[leader],round(100*hits[leader]/max(total,1),6),
            popular,words[popular],hits[popular],excess,round(hits[excess]-expected[excess],7),
            words[target],hits[target],round(expected[target],7)]


def rows():
    sheets,_,trial = fake.context()
    for name,space,pages,_,_ in fake.sites.sources():
        yield [name,space,0,*measure(pages,sheets)]
    book = trial(("Book",0))
    for seed in range(704000,704999):
        yield ["Mixed","Closed",seed,*measure(book,sheets,seed)]
    def run(seed):
        return ["Shared","Closed",seed,*measure(trial(("Shared",seed)),sheets)]
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,[684000+100*j for j in range(32)])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-all-doubles.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed total different leader wins share common used doubles excess gap copies hits expected".split())
        wr.writerows(data)
    for r in data[:6]:
        print(*r)
    for mode in ["Mixed","Shared"]:
        group = [r for r in data if r[0]==mode]
        print(mode,len(group),Counter(r[5] for r in group).most_common(5))
        print([(i,round(mean(r[i] for r in group),4),sum(r[i]>=data[0][i] for r in group)) for i in (3,4,6,7,9,10,12,13,14,15)])
