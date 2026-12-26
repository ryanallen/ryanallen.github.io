"""Choose a less common spelling using frequencies in separate artificial books."""
from collections import Counter, defaultdict
import csv
import importlib
import random

import grid
import numpy as np

memory = importlib.import_module("first-memory")
once, unused = memory.once, memory.unused


def rows():
    books = dict(once.books())
    tables = {k: dict(once.positions(b)) for k, b in books.items()}
    keep = set.intersection(*(set(b) for b in tables.values()))
    starts = {k for k in keep if not k[2] and books["Book"][k[:2]][0]}
    assert len(keep) == 25209 and len(starts) == 543
    rng = random.Random(537)
    yield ["Book", "-", "Usual", 0, 0, *memory.measures(tables["Book"], keep, starts)]
    first, second = [f"Writer {i}" for i in range(1, 5)], [f"Writer {i}" for i in range(5, 9)]
    for label, train, donors in (("A", first, second), ("B", second, first)):
        frequency = Counter(w for b in train for w in tables[b].values())
        for i in range(9, 17):
            name = f"Writer {i}"
            assert name not in train + donors and set(train).isdisjoint(donors)
            slots = tables[name]
            options = {}
            groups = defaultdict(set)
            for k in sorted(starts):
                shape = unused.shape(slots[k])
                opts = [tables[j][k] for j in [name, *donors] if unused.shape(tables[j][k]) == shape]
                rng.shuffle(opts)
                options[k] = opts
                groups[shape].update(opts)
            scrambled = {}
            for group in groups.values():
                keys = sorted(group)
                values = [frequency[w] for w in keys]
                rng.shuffle(values)
                scrambled.update(zip(keys, values))
            free = sum(len(set(o)) > 1 for o in options.values())
            for rule, counts in (("Usual", None), ("Random", None), ("Scrambled", scrambled), ("Rare", frequency)):
                new = slots.copy()
                for k, opts in options.items():
                    if rule != "Usual":
                        new[k] = min(opts, key=counts.__getitem__) if counts is not None else opts[0]
                changed = sum(new[k] != slots[k] for k in starts)
                yield [name, label, rule, free, changed, *memory.measures(new, keep, starts)]


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/first-rare.tsv").open("w", encoding="utf8", newline="") as f:
        wr = csv.writer(f, delimiter="\t", lineterminator="\n")
        wr.writerow("book set rule choice changed once again ordinary types local".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    print(data[0])
    for label in ["A", "B"]:
        actual = np.array(data[0][5:])
        results = {}
        for rule in ("Usual", "Random", "Scrambled", "Rare"):
            values = np.array([r[3:] for r in data[1:] if r[1:3] == [label, rule]])
            print(label, rule, values.mean(axis=0).round(3))
            results[rule] = abs(values[:, 2:] - actual)
        for base in ("Usual", "Random", "Scrambled"):
            wins = results["Rare"] < results[base]
            both = wins[:, :2].all(axis=1)
            print(label, base, wins.sum(axis=0), both[:4].sum(), both[4:].sum())
