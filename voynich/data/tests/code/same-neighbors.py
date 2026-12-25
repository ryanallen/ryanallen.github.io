"""Keep each pair and its page. Trade directions where both outside letters match.

    python tools/same-neighbors.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import numpy as np

which = importlib.import_module("which-first")


def pairs(pages, offset):
    plain, local, groups = {}, {}, defaultdict(list)
    ids, here, dirs, coins = [], [], [], []
    for pg, page in enumerate(pages):
        for line in page:
            for i in range(len(line)-1):
                if offset is not None and i % 2 != offset:
                    continue
                a, b = line[i:i+2]
                if a == b:
                    continue
                x, y = (a[0], a[-1]), (b[0], b[-1])
                if (x, a) > (y, b):
                    x, y, a, b, sign = y, x, b, a, -1
                else:
                    sign = 1
                num = plain.setdefault((a, b), len(plain))
                ids.append(num)
                here.append(local.setdefault((pg, num), len(local)))
                if x == y:
                    coins.append(len(dirs))
                else:
                    groups[pg, x, y].append(len(dirs))
                dirs.append(sign)
    ids, here, dirs = map(np.array, (ids, here, dirs))
    keep = np.bincount(ids)[ids] > np.bincount(here)[here]
    move = [np.array(g) for g in groups.values() if len(g) > 1 and
            keep[g].any() and np.ptp(dirs[g]) > 0]
    return ids[keep], here[keep], dirs, keep, move, np.array(coins, dtype=int)


def score(ids, here, direction):
    votes = np.bincount(ids, direction)[ids] - np.bincount(here, direction)[here]
    return (len(ids) + np.sign(votes) @ direction) / 2


def run(name, pages, offset, label):
    rng = np.random.default_rng(161)
    ids, here, dirs, keep, move, coins = pairs(pages, offset)
    n = len(ids)
    points = score(ids, here, dirs[keep])
    if offset is None:
        assert (n, points) == which.score(pages)
    seen, changed = [], []
    for _ in range(100):
        trial = dirs.copy()
        for g in move:
            trial[g] = rng.permutation(dirs[g])
        trial[coins] = rng.choice([-1, 1], len(coins))
        seen.append(score(ids, here, trial[keep]))
        changed.append(np.sum(trial[keep] != dirs[keep]))
    return [name, label, n, points, *[f"{100*x/n:.3f}" for x in
            (points, np.mean(changed), min(seen), np.mean(seen), max(seen), points-np.mean(seen))],
            sum(v >= points for v in seen)]


def main():
    rows = []
    for name, pages in which.books():
        for offset, label in [(None, "All"), (0, "Start at word 2"), (1, "Start at word 3")]:
            rows.append(run(name, pages, offset, label))
        print(*rows[-3:] if len(rows) <= 24 else [rows[-3]], sep="\n", flush=True)
    with (which.order.grid.ROOT / "meaning/same-neighbors.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("text selection pairs points right moved low mean high gap matches".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
