"""Do the same spellings begin paragraphs on different pages?"""
from collections import defaultdict
import csv
import importlib
import random

import numpy as np
import grid

unused = importlib.import_module("first-unused")
once = unused.once
draws = 1000


def count(starts, words):
    found = defaultdict(set)
    for k in starts:
        found[words[k]].add(k[0])
    return sum(len(group) > 1 for group in found.values())


def check(words, keep, starts, rng):
    by_place = [defaultdict(set) for _ in range(3)]
    for k in keep:
        place = 0 if k in starts else 1 if not k[2] else 2
        by_place[place][words[k]].add(k[0])
    hits = [[bool(group[words[k]] - {k[0]}) for group in by_place] for k in sorted(starts)]
    repeats = sum(any(v) for v in hits)
    lines = sorted((k for k in keep if not k[2]), key=lambda k: (words[k], k))
    groups = defaultdict(list)
    for i, k in enumerate(lines):
        r = once.meta[k[0]]
        if r["hand"].isdigit():
            groups[r["hand"], r["section"], r["currier"], unused.shape(words[k])].append(i)
    original = np.array([k in starts for k in lines])
    flags = np.broadcast_to(original, (draws + 1, len(lines))).copy()
    movable = 0
    for indices in groups.values():
        n = original[indices].sum()
        if 0 < n < len(indices):
            movable += n
            flags[1:, indices] = rng.permuted(flags[1:, indices], axis=1)
    assert np.all(flags.sum(axis=1) == len(starts))
    # Count each spelling once even if several paragraphs share it on a page.
    pairs = [(words[k], k[0]) for k in lines]
    first = [i for i, v in enumerate(pairs) if not i or pairs[i-1] != v]
    distinct = [i for i, pos in enumerate(first) if not i or pairs[first[i-1]][0] != pairs[pos][0]]
    marked = np.logical_or.reduceat(flags, first, axis=1)
    totals = (np.add.reduceat(marked, distinct, axis=1) >= 2).sum(axis=1)
    assert totals[0] == count(starts, words)
    compare = totals[1:]
    return [repeats, *np.sum(hits, axis=0), movable, totals[0], compare.mean(),
            totals[0] - compare.mean(), compare.min(), compare.max(),
            sum(compare >= totals[0]), sum(compare <= totals[0])]


def books():
    data = dict(once.books())
    tables = {k: dict(once.positions(b)) for k, b in data.items()}
    keep = set.intersection(*(set(b) for b in tables.values()))
    starts = {k for k in keep if not k[2] and data["Book"][k[:2]][0]}
    assert len(starts) == 543 and len(keep) == 25209
    writers = [k for k in tables if k.startswith("Writer ")]
    opts = {key: [tables[k][key] for k in writers] for key in starts}
    seq = {r["page"]: int(r["seq"]) for r in grid.read_tsv(grid.ORDERS) if r["order"] == "present"}
    choices = random.Random(521)
    for name, slots in tables.items():
        yield name, "Usual", slots, keep, starts
        if name not in writers:
            continue
        order = sorted(slots, key=lambda k: seq[k[0]])
        ranks = {k: choices.sample(range(len(writers)), len(writers)) for k in sorted(starts)}
        for rule in ("Random", "All earlier"):
            new, _ = unused.choose(name, rule, order, slots, opts, starts, ranks)
            assert all(k in starts or new[k] == w for k, w in slots.items())
            yield name, rule, new, keep, starts


if __name__ == "__main__":
    rng = np.random.default_rng(535)
    rows = [[name, rule, *check(words, keep, starts, rng)]
            for name, rule, words, keep, starts in books()]
    with (grid.ROOT / "meaning/first-again.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("book rule any paragraph other inside movable actual mean excess low high above below".split())
        for row in rows:
            wr.writerow([round(float(v), 4) if isinstance(v, float) else v for v in row])
    print(rows[0])
    for prefix, rule in (("Writer", "Usual"), ("Writer", "Random"), ("Writer", "All earlier"), ("Quadrada", "Usual")):
        values = np.array([r[2:] for r in rows if r[0].startswith(prefix) and r[1] == rule])
        print(prefix, rule, values.mean(axis=0).round(3), values[:,5].min(), values[:,5].max(),
              values[:,7].min(), values[:,7].max())
