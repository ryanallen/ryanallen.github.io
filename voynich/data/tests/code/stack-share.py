"""Among repeats, are those one line apart more often in the same place?

    python tools/stack-share.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
from itertools import combinations
import numpy as np

edge = importlib.import_module("stack-edges")
stack = edge.stack


def places(rows, k=6):
    locs = defaultdict(list)
    counts = np.zeros(4, dtype=int)
    for i, line in enumerate(rows):
        for x in range(1, len(line)-k):
            window = line[x:x+k]
            if "?" not in window:
                locs[window].append((i, x))
    for group in locs.values():
        for (i, a), (j, b) in combinations(group, 2):
            if not 1 <= j-i <= 5:
                continue
            if min(a, b)>1 and rows[i][a-1] == rows[j][b-1] != "?":
                continue
            where = 2*int(j-i>1)
            counts[where] += 1
            counts[where+1] += int(abs(a-b)<=1)
    return counts


def test(name, pages):
    whole = np.array([places(rows) for rows in pages])
    paired = whole[(whole[:, 0]>0) & (whole[:, 2]>0)]
    totals = paired.sum(axis=0)
    if len(paired) < 2:
        return [name, len(pages), len(paired), *totals, *(["Too few pages"]*5)]
    a = 100*paired[:, 1]/paired[:, 0]
    b = 100*paired[:, 3]/paired[:, 2]
    rng = np.random.default_rng(176)
    draws = rng.choice(a-b, (2000, len(a)), replace=True).mean(axis=1)
    low, high = np.quantile(draws, [.025, .975])
    return [name, len(pages), len(paired), *totals, *[f"{v:.3f}" for v in
            (a.mean(), b.mean(), (a-b).mean(), low, high)]]


def main():
    assert list(places(["xabcdefgy", "xabcdefgz", "xxabcdefgx"])) == [2, 2, 1, 1]
    assert list(places(["xabcdefgy", "xxxabcdefgz"])) == [1, 0, 0, 0]
    out = []
    for name, pages in stack.controls():
        out.append(test(name, pages))
    for name, style, pages in edge.pages():
        rows = [[line for line, start in p] for p in pages]
        out.append(test(name+" "+style, rows))
    for row in out[-15:]:
        print(*row)
    with (stack.grid.ROOT / "meaning/stack-share.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("text pages kept near same far aligned first later gap low high".split())
        writer.writerows(out)


if __name__ == "__main__":
    main()
