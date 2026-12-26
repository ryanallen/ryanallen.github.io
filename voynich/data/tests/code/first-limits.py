"""Bounds for paragraph starts given a fixed menu of invented words."""
import csv
import importlib

import grid
import numpy as np

again = importlib.import_module("first-again")
once, unused = again.once, again.unused


def bounds(words, starts, menus):
    blocked = {w for k, w in words.items() if k not in starts}
    available = [menu - blocked for menu in menus.values()]
    possible = sum(bool(v) for v in available)
    spellings = len(set().union(*available))
    locked = {k: next(iter(menu)) for k, menu in menus.items() if len(menu) == 1}
    assert len(menus) == len(starts)
    return len(locked), len(starts)-possible, possible, spellings, min(possible, spellings), again.count(locked, locked)


def rows():
    books = dict(once.books())
    tables = {k: dict(once.positions(b)) for k, b in books.items()}
    keep = set.intersection(*(set(b) for b in tables.values()))
    starts = {k for k in keep if not k[2] and books["Book"][k[:2]][0]}
    assert len(keep) == 25209 and len(starts) == 543
    for name in ["Book", *["Writer " + str(i) for i in range(9, 17)]]:
        words = tables[name]
        n = unused.measure(words, keep, starts)[0]
        cross = again.count(starts, words)
        own = {k: {words[k]} for k in starts}
        fixed = bounds(words, starts, own)
        assert fixed[-1] == cross and fixed[-2] >= n
        yield [name, "Fixed", n, cross, *fixed]
        if name == "Book":
            continue
        for rule in ("Both", "First", "Length", "Any"):
            menus = {k: menu.copy() for k, menu in own.items()}
            for k in starts:
                sign, length = unused.shape(words[k])
                for i in range(1, 9):
                    w = tables["Writer " + str(i)][k]
                    first, size = unused.shape(w)
                    if rule in ("Both", "First") and first != sign:
                        continue
                    if rule in ("Both", "Length") and size != length:
                        continue
                    menus[k].add(w)
            bound = bounds(words, starts, menus)
            assert bound[-1] <= cross and bound[-2] >= n
            yield [name, rule, n, cross, *bound]


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/first-limits.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("book rule once cross locked blocked free distinct ceiling floor".split())
        wr.writerows(data)
    print(data[0])
    for rule in ("Fixed", "Both", "First", "Length", "Any"):
        values = np.array([r[4:] for r in data[1:] if r[1] == rule])
        print(rule, values.mean(axis=0), values[:, -2:].tolist())
