"""Let each made-up book pick its own two words for the comparison."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import combinations
import random

import grid

fake = importlib.import_module("star-sheet-fake")


def sample(pages,sheets,shuffle=0):
    rng = random.Random(shuffle)
    freq,pairs = Counter(),Counter()
    places = defaultdict(dict)
    for p in sorted(sheets):
        lines = [a for l,i,a in pages[p]]
        items = [w for a in lines for w in a]
        if shuffle:
            rng.shuffle(items)
        freq.update(items)
        pos = 0
        for j,a in enumerate(lines):
            line = items[pos:pos+len(a)]
            pos += len(a)
            pairs.update(x for x,y in zip(line,line[1:]) if x==y)
            for k,w in enumerate(line):
                site = sheets[p],p,j
                places[w][site] = places[w].get(site,0)|(1<<k)
    def compare(key):
        x,y = key
        score = Counter()
        runs = 0
        sites = places[x].keys()|places[y].keys()
        for loc in sites:
            mask = places[x].get(loc,0)|places[y].get(loc,0)
            touching = mask & (mask>>1)
            if touching:
                runs += (touching & ~(touching>>1)).bit_count()
                if (mask & ~(mask>>1)).bit_count()>1:
                    score[loc[0]] += 1
        sheet = min(set(sheets.values()),key=lambda s:(-score[s],s))
        return [x,y,freq[x]+freq[y],pairs[x]+pairs[y],runs,sum(score.values()),sheet,score[sheet]]

    top = sorted(freq,key=lambda w:(-pairs[w],w))[:2]
    common = sorted(freq,key=lambda w:(-freq[w],w))[:20]
    best = min((compare(k) for k in combinations(sorted(common),2)),key=lambda r:(-r[7],-r[5],r[:2]))
    return sum(pairs.values()),[["Fixed",*compare(("qokeey","qokeedy"))],
                               ["Leaders",*compare(top)],["Best",*best]]


def rows():
    sheets,_,trial = fake.context()
    refs = {(r["source"],r["spaces"],int(r["seed"])):r for r in grid.read_tsv(grid.ROOT/"meaning/star-all-doubles.tsv")}
    def evaluate(name,space,seed,pages):
        total,results = sample(pages,sheets,seed if name=="Mixed" else 0)
        ref = refs[name,space,seed]
        assert total==int(ref["total"]) and results[1][1]==ref["leader"]
        return [[name,space,seed,*r] for r in results]
    for name,space,pages,_,_ in fake.sites.sources():
        yield from evaluate(name,space,0,pages)
        if (name,space)==("ZL","Closed"):
            original = pages
    def simulate(seed):
        return evaluate("Shared","Closed",seed,trial(("Shared",seed)))
    with ThreadPoolExecutor(2) as pool:
        for block in pool.map(simulate,range(684000,687200,100)):
            yield from block
    for seed in range(704000,704999):
        yield from evaluate("Mixed","Closed",seed,original)


if __name__=="__main__":
    data = list(rows())
    assert data[0][-3:]==[14,"T6",10]
    with (grid.ROOT/"meaning/star-pair-search.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed rule one two marks doubles runs hits sheet high".split())
        wr.writerows(data)
    print(len(data))
    for r in data[:18]:
        print(*r)
    for base in data[:3]:
        for mode in ("Shared","Mixed"):
            group = [r for r in data if r[0]==mode and r[3]==base[3]]
            print(base[3],mode,len(group),max(r[-1] for r in group),sum(r[-1]>=base[-1] for r in group),
                  sum(r[-3]>=base[-3] for r in group),Counter(r[-1] for r in group))
