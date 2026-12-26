"""Test the two optional word preferences together on invented plant pages."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

warm = importlib.import_module("first-warm")
long = warm.long


def counts(words, starts):
    pairs = Counter()
    same = 0
    for (p, line, i), w in words.items():
        before = words.get((p, line, i-1))
        if before is not None:
            pairs[p, before, w] += 1
            same += w == before
    n = sum(pairs.values())
    repeat = n-len(pairs)
    stats = warm.measure(words, starts)
    return [*stats[:5], stats[7], n, same, 100*same/n, repeat, 100*repeat/n]


def rows():
    tables, real, starts = long.layout()
    t, w, s = warm.subset(tables, "Plants", real, starts)
    assert len(s) == 141 and len(t["pages"]) == 80
    yield ["Book", "-", *counts(w, s)]
    code = warm.display_code(long.node)
    key = "new Writer(T,seed+index)"
    assert code.count(key) == 1
    variants = {"Usual": (False, False), "Longer": (True, False), "Second": (False, True), "Both": (True, True)}

    def run(pair):
        seed, rule = pair
        a, b = variants[rule]
        active = "new Writer(T,seed+index,{longStart:%d,secondTurn:%d})" % (a, b)
        words = warm.generate(t, seed, "Usual", w, code.replace(key, active))
        return [rule, seed, *counts(words, s)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run, [(544000+i*100, rule) for i in range(8) for rule in variants])


if __name__ == "__main__":
    test = {("a","l",0):"ca", ("a","l",1):"ca", ("a","l",2):"ca",
            ("a","l",4):"ca", ("b","l",0):"ca", ("b","l",1):"ca", ("b","m",0):"ba"}
    assert counts(test, {("a","l",0),("b","l",0)})[-5:-1] == [3,3,100,1]
    data = list(rows())
    with (grid.ROOT / "meaning/first-together.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed starts length long once again local pairs same samepct repeat repeatpct".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    print(data[0])
    scores = {}
    for rule in ("Usual", "Longer", "Second", "Both"):
        v = np.array([r[2:] for r in data if r[0] == rule])
        print(rule, v.mean(axis=0).round(3))
        scores[rule] = abs(v - np.array(data[0][2:]))
    for base in ("Usual", "Longer", "Second"):
        print(base, (scores["Both"] < scores[base]).sum(axis=0))
