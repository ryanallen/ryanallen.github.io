"""Split the shortfall of doubles by frequency in each book."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

fake = importlib.import_module("star-sheet-fake")
bins = [(2,4),(5,9),(10,19),(20,49),(50,99),(100,None),(2,49)]


def compare(pages,sheets):
    words,seen,hits,expected = Counter(),Counter(),Counter(),Counter()
    for p in sorted(sheets):
        lines = [a for l,i,a in pages[p]]
        counts = Counter(w for line in lines for w in line)
        n = sum(counts.values())
        words.update(counts)
        for a in lines:
            seen.update(a[:-1])
            hits.update(x for x,y in zip(a,a[1:]) if x==y)
        for w,k in counts.items():
            expected[w] += (n-len(lines))*k*(k-1)/(n*(n-1))
    for lo,hi in bins:
        which = [w for w,n in words.items() if n>=lo and (hi is None or n<=hi)]
        places = sum(seen[w] for w in which)
        different = sum(hits[w]>0 for w in which)
        actual = sum(hits[w] for w in which)
        chance = sum(expected[w] for w in which)
        per = 1000/places if places else 0
        yield [str(lo)+"-"+str(hi) if hi else str(lo)+"+",len(which),places,different,actual,
               *[round(x,7) for x in (chance,actual-chance,actual*per,(actual-chance)*per)]]


def rows():
    sheets,_,trial = fake.context()
    for name,space,pages,_,_ in fake.sites.sources():
        for r in compare(pages,sheets):
            yield [name,space,0,*r]
    def run(seed):
        return [["Shared","Closed",seed,*r] for r in compare(trial(("Shared",seed)),sheets)]
    with ThreadPoolExecutor(3) as pool:
        for group in pool.map(run,[684000+100*j for j in range(32)]):
            yield from group


if __name__=="__main__":
    data = list(rows())
    prior = {(r["source"],r["spaces"],int(r["seed"])):r for r in grid.read_tsv(grid.ROOT/"meaning/star-all-doubles.tsv")}
    for k in range(0,len(data),len(bins)):
        block = data[k:k+len(bins)-1]
        ref = prior[tuple(data[k][:3])]
        assert sum(r[6] for r in block)==int(ref["different"])
        assert sum(r[7] for r in block)==int(ref["total"])
    with (grid.ROOT/"meaning/star-by-use.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed band words places types doubles expected extra rate above".split())
        wr.writerows(data)
    print(len(data))
    for r in data[:len(bins)]:
        group = [a for a in data if a[3]==r[3] and a[0]=="Shared"]
        print(*r)
        print("mean",[round(mean(a[i] for a in group),4) for i in range(4,12)],
              "met",[sum(a[i]>=r[i] for a in group) for i in (7,9,11)])
