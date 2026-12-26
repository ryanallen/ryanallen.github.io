"""Count agreed spellings confined to one pair of leaves, keeping both sides together."""
from collections import Counter,defaultdict
import csv
import importlib
import random

import grid

clear = importlib.import_module("star-clear")
folds = importlib.import_module("star-folds")


def rows():
    sheets,labels,items = clear.prepare()
    _,actual,choices = folds.arrangements(sheets)
    def report(pages,seed):
        leaves = [p[:-1] for p in pages]
        counts = Counter()
        words = defaultdict(list)
        for word,agree,seen in items:
            ids = tuple(sorted({leaves[i] for i in seen}))
            if len(ids)!=2 or len({leaves[i] for i in agree})!=2:
                continue
            counts[ids] += 1
            if not seed:
                words[ids].append(word)
        def score(g):
            return sum(counts[pair] for pair in g)
        best = max(choices,key=score)
        if not seed:
            print([(g,words[g]) for g in actual])
        return ["Mixed" if seed else "Book",seed,*[counts[g] for g in actual],
                score(actual),score(best),sum(score(g)>=score(actual) for g in choices),
                " ".join(a[1:]+"-"+b[1:] for a,b in best),
                *[" ".join(words[g]) or "-" for g in actual]]
    yield report(labels,0)
    for seed in range(690000,690499):
        pages = labels[:]
        random.Random(seed).shuffle(pages)
        yield report(pages,seed)


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-agreed-folds.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed t1 t2 t5 t6 total high rank best a b c d".split())
        wr.writerows(data)
    print(data[0][:10])
    print([sum(r[i]>=data[0][i] for r in data[1:]) for i in range(2,8)],
          sum(r[8]<=data[0][8] for r in data[1:]),sum(r[7]>=data[0][6] for r in data[1:]))
