"""How much of the gap in repeats comes from words common on other sheets?"""
from collections import Counter, defaultdict
import csv
import importlib
from math import comb

import grid
import numpy as np

forty = importlib.import_module("plant-forty")
other = forty.other


def contributions(ws, k):
    n = len(ws)
    ways = comb(n, k)
    return {w: (v*k*ways-n*(ways-comb(n-v, k)))/(n*ways) for w,v in Counter(ws).items()}


def measure(words, pages):
    book = Counter(words.values())
    by = defaultdict(list)
    sheets = defaultdict(Counter)
    for (p, l, i), w in words.items():
        by[p].append(w)
    for p, sheet in pages:
        sheets[sheet].update(by[p])
    common = {}
    for sheet, counts in sheets.items():
        rest = book-counts
        common[sheet] = set(sorted(rest, key=lambda w: (-rest[w],w))[:10])
    parts = []
    effect = Counter()
    for i, (p, sheet) in enumerate(pages):
        ws = by[p]
        top = common[sheet]
        amounts = contributions(ws, 40)
        total = sum(amounts.values())
        assert np.isclose(total, .4*forty.reuse(ws, 40))
        freq = sum(amounts.get(w, 0) for w in top)
        count = 40*sum(w in top for w in ws)/len(ws)
        parts.append([count, freq, total-freq])
        for w, x in amounts.items():
            effect[w] += x/39 if i < 39 else -x/39
    a = np.mean(parts[:39], axis=0)
    b = np.mean(parts[39:], axis=0)
    lead = min(effect, key=lambda w: (-effect[w], w))
    gap = sum((a-b)[1:])
    assert np.isclose(sum(effect.values()), gap)
    return [*a, *b, gap, a[1]-b[1], a[2]-b[2], lead, effect[lead]]


def rows():
    tables, real, starts = other.long.layout()
    t, w, _ = other.warm.subset(tables, "Plants", real, starts)
    pages = [(p[0], p[1]) for p in t["pages"][2:]]
    assert len(set(pages)) == len(pages) == 78

    def split(words, rule, seed):
        return [[rule, seed, *measure(words, pages)]]

    yield from split(w, "Book", "-")
    yield from other.generate(t, w, split, 560400)


if __name__ == "__main__":
    from itertools import combinations
    test = "aaaaabbcde"
    for k in (1, 2, 5, 10):
        for w, x in contributions(test, k).items():
            assert np.isclose(x, np.mean([max(0, s.count(w)-1) for s in combinations(test, k)]))
    data = list(rows())
    with (grid.ROOT / "meaning/plant-ten.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed first top rest last common other gap ten outside lead most".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    print(data[0])
    for name in ("Usual", "Three"):
        v = np.array([r[2:-2]+r[-1:] for r in data if r[0] == name])
        print(name, v.mean(0).round(4), v.min(0).round(4), v.max(0).round(4))
