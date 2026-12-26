"""Compare word reuse on plant pages after giving every page equal space."""
from collections import Counter, defaultdict
import csv
import importlib
from math import comb

import grid
import numpy as np

other = importlib.import_module("plant-other")


def reuse(words, k):
    n = len(words)
    assert n >= k > 0
    ways = comb(n, k)
    # For each spelling, count samples in which it occurs at least once.
    distinct = sum(ways - comb(n - v, k) for v in Counter(words).values())
    return 100 * (k * ways - distinct) / (k * ways)


def measure(words, pages, by, masks):
    lines = defaultdict(list)
    for (p, l, i), w in words.items():
        lines[p].append(w)
    values = np.array([[reuse(ws, 40), reuse(ws[:40], 40), reuse(ws[-40:], 40)]
                       for p in pages for ws in [lines[p]]])
    a, b = values[:39].mean(0), values[39:].mean(0)
    x = values[:, 0]

    def gap(take):
        return x[:39][take[:39]].mean()-x[39:][take[39:]].mean()

    drops = [gap(by != sheet) for sheet in set(by)]
    obs = gap(by != "C1")
    y = x[by != "C1"]
    draws = (masks @ y)/masks.sum(1) - ((1-masks) @ y)/(1-masks).sum(1)
    rate = (1+np.sum(np.abs(draws) >= abs(obs)-1e-10))/(1+len(draws))
    return [a[0], b[0], *(a-b), min(drops), max(drops), obs, rate]


def rows():
    tables, real, starts = other.long.layout()
    t, w, _ = other.warm.subset(tables, "Plants", real, starts)
    pages = [p[0] for p in t["pages"][2:]]
    by = np.array([p[1] for p in t["pages"][2:]])
    assert len(set(pages)) == 78 and set(by[:39]) & set(by[39:]) == {"C1"}
    keys, index = np.unique(by[by != "C1"], return_inverse=True)
    cut = len(set(by[:39])-{"C1"})
    rng = np.random.default_rng(559)
    masks = (rng.random((9999, len(keys))).argsort(axis=1) < cut)[:, index].astype(float)
    assert len(keys) == 19 and cut == 10

    def split(words, rule, seed):
        return [[rule, seed, *measure(words, pages, by, masks)]]

    yield from split(w, "Book", "-")
    yield from other.generate(t, w, split, 559200)


if __name__ == "__main__":
    from itertools import combinations
    test = "aaabbbcdef"
    for k in range(1, 11):
        assert np.isclose(reuse(test, k), np.mean([100*(1-len(set(x))/k) for x in combinations(test, k)]))
    data = list(rows())
    with (grid.ROOT / "meaning/plant-forty.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed first last gap head tail low high whole chance".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    for name in ("Book", "Usual", "Three"):
        a = np.array([r[2:] for r in data if r[0] == name])
        print(name, a.mean(0).round(4), a[:,2].min(), a[:,2].max())
