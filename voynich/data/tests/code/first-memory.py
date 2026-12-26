"""Compare paragraph openers chosen with a long or short memory."""
from collections import Counter, defaultdict, deque
import csv
import importlib
import random

import grid
import numpy as np

again = importlib.import_module("first-again")
once, unused = again.once, again.unused


def measures(words, keep, starts):
    n, _, line, types, local, _, _ = unused.measure(words, keep, starts)
    return n, again.count(starts, words), line, types, local


def try_words(slots, order, lines, candidates, rule):
    history = defaultdict(lambda: deque(maxlen=2))
    out = {}
    all_seen = set()
    for page, keys in order:
        meta = once.meta[page]
        recent = history[meta["hand"], meta["section"]]
        banned = set().union(*recent)
        current = set()
        for k in keys:
            w = slots[k]
            if k in candidates:
                choices = candidates[k]
                past = all_seen if rule == "Whole" else banned
                w = next((s for s in choices if rule == "Random" or s not in past), choices[0])
                assert unused.shape(w) == unused.shape(slots[k])
            out[k] = w
            all_seen.add(w)
            current.add(w)
            banned.add(w)
        if lines[page] >= 6:
            recent.append(current)
    assert len(out) == len(slots)
    return out


def rows():
    books = dict(once.books())
    tables = {k: dict(once.positions(b)) for k, b in books.items()}
    keep = set.intersection(*(set(b) for b in tables.values()))
    starts = {k for k in keep if not k[2] and books["Book"][k[:2]][0]}
    assert len(starts) == 543 and len(keep) == 25209
    seq = {r["page"]: int(r["seq"]) for r in grid.read_tsv(grid.ORDERS) if r["order"] == "present"}
    rng = random.Random(536)
    pool = ["Writer " + str(i) for i in range(1, 9)]
    yield ["Book", "Usual", 0, 0, 0, *measures(tables["Book"], keep, starts)]
    for i in range(9, 17):
        name = "Writer " + str(i)
        slots = tables[name]
        lines = Counter(p for p, l in books[name])
        by = defaultdict(list)
        for k in slots:
            by[k[0]].append(k)
        order = sorted(by.items(), key=lambda item: seq[item[0]])
        yield [name, "Usual", 0, 0, 0, *measures(slots, keep, starts)]
        draws = {k: rng.sample(pool, len(pool)) for k in sorted(starts)}
        # A random place for the target word, shared by the three memory rules.
        ranks = {k: rng.random() for k in sorted(starts)}
        for n in (2, 4, 8):
            options = {}
            for k in sorted(starts):
                w = slots[k]
                opts = [tables[j][k] for j in draws[k][:n]]
                opts = [v for v in opts if unused.shape(v) == unused.shape(w)]
                opts.insert(int(ranks[k] * (1 + len(opts))), w)
                options[k] = opts
            choice = sum(len(set(v)) > 1 for v in options.values())
            for rule in ("Random", "Two", "Whole"):
                new = try_words(slots, order, lines, options, rule)
                changes = sum(new[k] != slots[k] for k in starts)
                yield [name, rule, n, choice, changes, *measures(new, keep, starts)]


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/first-memory.tsv").open("w", encoding="utf8", newline="") as f:
        wr = csv.writer(f, delimiter="\t", lineterminator="\n")
        wr.writerow("book rule extra choice changed once again ordinary types local".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    print(data[0])
    for n in (0, 2, 4, 8):
        for rule in (["Usual"] if not n else ["Random", "Two", "Whole"]):
            values = np.array([r[3:] for r in data[1:] if r[1:3] == [rule, n]])
            assert len(values) == 8
            print(n, rule, values.mean(axis=0).round(3), values[:, 2:4].min(axis=0), values[:, 2:4].max(axis=0))
