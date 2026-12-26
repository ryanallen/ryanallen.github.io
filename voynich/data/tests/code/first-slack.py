"""Try allowing one more or one fewer sign in an invented opening word."""
from collections import Counter, defaultdict
import csv
import importlib
import random

import grid
import numpy as np

memory = importlib.import_module("first-memory")
once, unused = memory.once, memory.unused


def measure(words, keep, starts):
    sizes = [unused.shape(words[k])[1] for k in starts]
    return [*memory.measures(words, keep, starts), np.mean(sizes), 100 * np.mean(np.array(sizes) >= 7)]


def rows():
    books = dict(once.books())
    tables = {k: dict(once.positions(b)) for k, b in books.items()}
    keep = set.intersection(*(set(b) for b in tables.values()))
    starts = {k for k in keep if not k[2] and books["Book"][k[:2]][0]}
    assert len(keep) == 25209 and len(starts) == 543
    rng = random.Random(540)
    yield ["Book", "-", "Usual", 0, 0, *measure(tables["Book"], keep, starts)]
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
                opts = [tables[j][k] for j in [name, *donors] if unused.shape(tables[j][k])[0] == shape[0]
                        and abs(unused.shape(tables[j][k])[1] - shape[1]) <= 1]
                rng.shuffle(opts)
                options[k] = opts
                for w in opts:
                    groups[unused.shape(w)].add(w)
            scrambled = {}
            for group in groups.values():
                keys = sorted(group)
                values = [frequency[w] for w in keys]
                rng.shuffle(values)
                scrambled.update(zip(keys, values))
            free = sum(len(set(o)) > 1 for o in options.values())
            order = [k for k in slots if k in starts]
            assert len(order) == len(starts)
            for rule, counts in (("Usual", None), ("Random", None), ("Scrambled", scrambled), ("Rare", frequency)):
                for limit in ([False] if rule == "Usual" else [False, True]):
                    new = slots.copy()
                    change = 0
                    for k in order:
                        if rule == "Usual":
                            continue
                        n = unused.shape(slots[k])[1]
                        opts = [w for w in options[k] if not limit or abs(change + unused.shape(w)[1] - n) <= 1]
                        new[k] = min(opts, key=counts.__getitem__) if counts is not None else opts[0]
                        change += unused.shape(new[k])[1] - n
                        assert not limit or abs(change) <= 1
                    changed = sum(new[k] != slots[k] for k in starts)
                    yield [name, label, rule + (" balanced" if limit else ""), free, changed, *measure(new, keep, starts)]


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/first-slack.tsv").open("w", encoding="utf8", newline="") as f:
        wr = csv.writer(f, delimiter="\t", lineterminator="\n")
        wr.writerow("book set rule choice changed once again ordinary types local length long".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    print(data[0])
    for label in ["A", "B"]:
        actual = np.array(data[0][5:])
        results = {}
        for rule in ("Usual", "Random", "Scrambled", "Rare", "Random balanced", "Scrambled balanced", "Rare balanced"):
            values = np.array([r[3:] for r in data[1:] if r[1:3] == [label, rule]])
            print(label, rule, values.mean(axis=0).round(3))
            results[rule] = abs(values[:, 2:] - actual)
        for base in ("Usual", "Random", "Scrambled"):
            wins = results["Rare"] < results[base]
            balanced = results["Rare balanced"] < results[base if base=="Usual" else base+" balanced"]
            print("Balanced", label, base, balanced.sum(axis=0), balanced[:,:2].all(axis=1).sum())
            both = wins[:, :2].all(axis=1)
            print(label, base, wins.sum(axis=0), both[:4].sum(), both[4:].sum())
