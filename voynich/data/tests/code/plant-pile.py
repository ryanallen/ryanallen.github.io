"""Where do repeat words collect within each half of the plant sample?"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

run = importlib.import_module("plant-run")
other = run.other


def averages(by, pages, how):
    group = defaultdict(list)
    size = Counter()
    for p,s in pages:
        key = p if how == "Page" else s if how == "Sheet" else "All"
        group[key].extend(by[p])
        size[key] += 1
    totals = Counter()
    for key,ws in group.items():
        for word,n in run.ten.contributions(ws, 40).items():
            totals[word] += n*size[key]/len(pages)
    return totals


def score(words, pages):
    by = defaultdict(list)
    for (p, l, i), w in words.items():
        by[p].append(w)
    gaps = []
    out = []
    for how in ("Page","Sheet","Pile"):
        a = averages(by, pages[:39], how)
        b = averages(by, pages[39:], how)
        diff = a.copy()
        diff.subtract(b)
        gaps.append(diff)
        out.extend([sum(a.values()),sum(b.values()),sum(diff.values())])
    residual = gaps[0].copy()
    residual.subtract(gaps[2])
    lead = min(residual, key=lambda w: (-residual[w],w))
    assert np.isclose(sum(residual.values()),out[2]-out[8])
    return [*out, sum(residual.values()), gaps[0]["chor"], gaps[2]["chor"],
            residual["chor"], lead, residual[lead]]


def rows():
    t, w, s = other.long.layout()
    t, w, _ = other.warm.subset(t, "Plants", w, s)
    pages = [(p[0],p[1]) for p in t["pages"][2:]]
    assert len(pages) == 78
    yield ["Book", "-", *score(w, pages)]

    def trial(pair):
        seed, rule = pair
        words = other.warm.generate(t, seed, rule, w, run.node)
        return [rule, seed, *score(words, pages)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial, [(561600+i, rule) for i in range(40) for rule in ("Shared","Fresh")])


if __name__ == "__main__":
    d = {"a":["x"]*40,"b":["y"]*40, "c":["z"]*40}
    p = [("a",1),("b",1),("c",2)]
    assert sum(averages(d,p,"Page").values()) == 39
    assert np.isclose(averages(d,p,"Sheet")["z"],13)
    assert np.isclose(sum(averages(d,p,"Pile").values()),.4*run.ten.forty.reuse(sum(d.values(),[]),40))
    data = list(rows())
    with (grid.ROOT / "meaning/plant-pile.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed a b diff c d sheet e f pile residual chor mixed left lead most".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print(data[0])
    for rule in ("Shared","Fresh"):
        v = np.array([r[2:-2]+r[-1:] for r in data if r[0] == rule])
        print(rule, v.mean(0).round(4), v.min(0).round(4), v.max(0).round(4),sep="\n")
