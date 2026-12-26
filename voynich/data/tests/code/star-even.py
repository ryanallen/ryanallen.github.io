"""Count shared words after equally large draws, including words missed elsewhere."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import combinations,product
from math import comb
import random
from statistics import mean

import grid

draw = importlib.import_module("star-fair-draw")


def scores(pages, take):
    byword = defaultdict(list)
    for p in sorted(pages):
        n = len(pages[p])
        assert n>=take
        ways = comb(n,take)
        missing = {}
        for word,k in Counter(pages[p]).items():
            if k not in missing:
                missing[k] = comb(n-k,take)/ways
            byword[word].append((p,missing[k]))
    totals = Counter()
    for places in byword.values():
        if len(places)<2:
            continue
        # Keep only outcomes with at most three pages showing this word.
        states = {():1.}
        for page,miss in places:
            updated = {}
            for key,mass in states.items():
                if miss:
                    updated[key] = mass*miss
                if len(key)<3:
                    updated[(*key,page)] = mass*(1-miss)
            states = updated
        totals.update({key:v for key,v in states.items() if len(key)>=2})
    return {g:totals[g]+sum(totals[e] for e in combinations(g,2))
            for g in combinations(sorted(pages),3)}


def check():
    sample = {"A":"aabc","B":"aabd","C":"aacc","D":"cbbe"}
    exact = scores(sample,2)
    brute = Counter()
    draws = list(product(*(list(combinations(sample[p],2)) for p in sample)))
    for rows in draws:
        seen = {w:{p for p,row in zip(sample,rows) if w in row} for w in "abcd"}
        for key in exact:
            brute[key] += sum(len(v)>=2 and v<=set(key) for v in seen.values())
    assert all(abs(v-brute[key]/len(draws))<1e-10 for key,v in exact.items())
    print("Checked",len(draws),"draws")


def mix(pages,seed):
    rng = random.Random(seed)
    lengths = {v:min(len(draw.match.variety.signs(v)),11) for words in pages.values() for v in words}
    bins = defaultdict(list)
    for words in pages.values():
        for v in words:
            bins[lengths[v]].append(v)
    for stack in bins.values():
        rng.shuffle(stack)
    return {p:[bins[lengths[v]].pop() for v in words] for p,words in pages.items()}


def rows():
    fake = draw.match.fake
    sheets,_,trial = fake.context()
    target = tuple(sorted(p for p in sheets if sheets[p]=="T2"))
    def words(pages):
        return {p:[w for _,_,a in pages[p] for w in a] for p in sorted(sheets)}
    def report(name,space,seed,pages):
        vals = scores(pages,200)
        assert len(vals)==364
        high = max(vals,key=vals.get)
        x = vals[target]
        return [name,space,seed,round(x,7),sum(v>=x-1e-10 for v in vals.values()),
                round(mean(vals.values()),7),round(vals[high],7)," ".join(high)]
    for name,space,pages,_,_ in fake.sites.sources():
        yield report(name,space,0,words(pages))
    real = words(trial(("Book",0)))
    for seed in range(686000,686099):
        yield report("Mixed","Closed",seed,mix(real,seed))
    def run(seed):
        return report("Shared","Closed",seed,words(trial(("Shared",seed))))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,[684000+100*j for j in range(32)])


if __name__=="__main__":
    check()
    data = list(rows())
    with (grid.ROOT/"meaning/star-even.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed score rank average high group".split())
        wr.writerows(data)
    for r in data[:6]:
        print(*r)
    for mode in ["Mixed","Shared"]:
        rows_here = [r for r in data if r[0]==mode]
        print(mode,len(rows_here),[sum(r[i]>=data[0][3] for r in rows_here) for i in (3,6)],
              sum(r[6]>=data[0][6] for r in rows_here),
              [mean(r[i] for r in rows_here) for i in (3,5,6)])
