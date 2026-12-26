"""Maximize single-use paragraph openers under a fixed list of choices."""
from collections import Counter, defaultdict
import csv
import importlib
from itertools import product
import random

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

import grid

again = importlib.import_module("first-again")
once, unused = again.once, again.unused


def score(chosen, blocked):
    return sum(n == 1 and w not in blocked for w, n in Counter(chosen).items())


def best(menus, blocked):
    edges = [(i, w) for i, menu in enumerate(menus) for w in sorted(menu)]
    slots = defaultdict(list)
    words = defaultdict(list)
    for j, (i, w) in enumerate(edges):
        slots[i].append(j)
        if w not in blocked:
            words[w].append(j)
    size = len(edges) + len(words)
    cost = np.zeros(size)
    cost[len(edges):] = -1
    row, col, val, lo, hi = [], [], [], [], []

    def add(ids, weights, lower, upper):
        row.extend([len(lo)] * len(ids))
        col.extend(ids)
        val.extend(weights)
        lo.append(lower)
        hi.append(upper)

    for i in range(len(menus)):
        add(slots[i], [1]*len(slots[i]), 1, 1)
    for flag, ids in enumerate(words.values(), len(edges)):
        # A word can earn a point only when exactly one position picks it.
        n = len(ids)
        add(ids + [flag], [1]*n + [-1], 0, np.inf)
        add(ids + [flag], [1]*n + [n-1], -np.inf, n)
    matrix = coo_matrix((val, (row, col)), shape=(len(lo), size)).tocsc()
    solution = milp(cost, integrality=1, bounds=Bounds(0, 1),
                    constraints=LinearConstraint(matrix, lo, hi),
                    options={"mip_rel_gap": 0.0})
    assert solution.success and abs(solution.mip_gap) < 1e-8
    selected = {i: w for j, (i, w) in enumerate(edges) if solution.x[j] > .5}
    chosen = [selected[i] for i in range(len(menus))]
    assert abs(score(chosen, blocked) + solution.fun) < 1e-7
    return chosen


def test():
    rng = random.Random(539)
    for _ in range(80):
        menus = [set(rng.sample("abcde", rng.randint(1, 3))) for j in range(rng.randint(1, 6))]
        blocked = set(rng.sample("abcde", rng.randint(0, 5)))
        actual = score(best(menus, blocked), blocked)
        assert actual == max(score(ws, blocked) for ws in product(*menus))


def rows():
    books = dict(once.books())
    tables = {k: dict(once.positions(b)) for k, b in books.items()}
    keep = set.intersection(*(set(b) for b in tables.values()))
    starts = {k for k in keep if not k[2] and books["Book"][k[:2]][0]}
    assert len(keep) == 25209 and len(starts) == 543
    for name in ["Book", *["Writer " + str(i) for i in range(9, 17)]]:
        words = tables[name]
        order = sorted(starts)
        blocked = {w for k, w in words.items() if k not in starts}
        current = score([words[k] for k in order], blocked)
        yield [name, "Fixed", 0, 0, current, current, again.count(starts, words)]
        if name == "Book":
            continue
        for rule in ("Both", "One sign", "Length"):
            menus = []
            for k in order:
                menu = {words[k]}
                first, n = unused.shape(words[k])
                for i in range(1, 9):
                    word = tables["Writer " + str(i)][k]
                    initial, size = unused.shape(word)
                    if rule != "Length" and initial != first:
                        continue
                    if abs(size - n) <= int(rule == "One sign"):
                        menu.add(word)
                menus.append(menu)
            chosen = best(menus, blocked)
            new = dict(words)
            new.update(zip(order, chosen))
            n = score(chosen, blocked)
            assert n >= current and n == unused.measure(new, keep, starts)[0]
            assert all(w in opts for w, opts in zip(chosen, menus))
            yield [name, rule, sum(len(s)>1 for s in menus), sum(words[k]!=new[k] for k in starts),
                   current, n, again.count(starts, new)]


if __name__ == "__main__":
    test()
    print("80 exact checks passed")
    data = list(rows())
    with (grid.ROOT / "meaning/first-best.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("book rule choice changed current best again".split())
        wr.writerows(data)
    print(data[0])
    for rule in ("Both", "One sign", "Length"):
        values = np.array([r[2:] for r in data if r[1] == rule])
        print(rule, values.mean(axis=0), values[:, -2:].tolist())
