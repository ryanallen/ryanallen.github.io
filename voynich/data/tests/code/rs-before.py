"""Which letter precedes the disputed r and s endings?

    python tools/rs-before.py sources/corpora
"""
from collections import Counter, defaultdict
import csv
import importlib
import random
from statistics import mean
import grid

places = importlib.import_module("rs-places")


def main():
    data = list(places.locations())
    blocks = defaultdict(list)
    actual = defaultdict(list)
    for p,k,i,h,a,b,c in data:
        blocks[p,a[-1]].append(a[-2:])
        if a!=b==c:
            actual[p,a[-1]].append(a[-2:])
    total = Counter(a[-2:] for p,k,i,h,a,b,c in data)
    observed = Counter(x for v in actual.values() for x in v)
    assert observed["as"]==5 and sum(observed.values())==16
    rng = random.Random(233)
    random_counts = []
    random_pages = []
    winners = []
    for _ in range(10000):
        counts,pages = Counter(),Counter()
        for key,values in actual.items():
            chosen = rng.sample(blocks[key],len(values))
            counts.update(chosen)
            pages.update(set(chosen))
        random_counts.append(counts)
        random_pages.append(pages)
        winners.append(max(counts.values()))
    rows = []
    for x,n in sorted(total.items(),key=lambda kv:(-observed[kv[0]],-kv[1],kv[0])):
        p = sum(x in v for v in actual.values())
        hits = [c[x] for c in random_counts]
        rows.append([x,n,observed[x],p,f"{mean(hits):.3f}",sum(v>=observed[x] for v in hits),
                     sum(c[x]>=p for c in random_pages),sum(v>=observed[x] for v in winners)])
    print("endings",len(rows))
    print(*rows[:10],sep="\n")
    with (grid.ROOT/"meaning/rs-before.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pair total hits pages expected high spread any".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
