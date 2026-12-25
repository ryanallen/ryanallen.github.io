"""Does the spelling preferred elsewhere in a file single out genuine variants?

    python tools/votes-apart.py sources/corpora
"""
from collections import Counter, defaultdict
import csv
import importlib
import random

whose = importlib.import_module("whose-word")


def measure(groups, truth):
    same = other = weights = 0
    used = set()
    for key, values in groups.items():
        pos = [v for tail, v in values if truth[tail]]
        neg = [v for tail, v in values if not truth[tail]]
        w = min(len(pos), len(neg))
        if w:
            same += w*sum(pos)/len(pos)
            other += w*sum(neg)/len(neg)
            weights += w
            used.add(key[0])
    return len(used), weights, *[100*v/weights for v in (same, other, same-other)]


def main():
    counts, ids = whose.read()
    pairs = list(whose.book.families(counts, "p", "b"))
    total = Counter()
    for tail, votes in pairs:
        for doc, vote in votes:
            total[doc] += vote
    truth, pool = {}, defaultdict(list)
    cells = defaultdict(list)
    for tail, votes in pairs:
        points = [(doc, .5*(1+(total[doc]*v > 1)-(total[doc]*v < 1))) for doc, v in votes]
        label = whose.group(ids, "p"+tail, "b"+tail)
        if label == "Missing number":
            continue
        truth[tail] = label == "Shared entry"
        p = sum(v == 1 for _, v in votes)
        match = (p.bit_length(), (len(votes)-p).bit_length())
        pool[match].append(tail)
        for doc, points_for_guess in points:
            cells[doc, match].append((tail, points_for_guess))
    assert (len(truth), sum(truth.values())) == (511, 416)
    rng = random.Random(165)
    data = []
    for t in range(101):
        mixed = truth.copy()
        if t:
            for tails in pool.values():
                labels = [truth[k] for k in tails]
                rng.shuffle(labels)
                mixed.update(zip(tails, labels))
        n, w, left, right, diff = measure(cells, mixed)
        data.append([t, n, w, *[f"{v:.3f}" for v in (left, right, diff)]])
    print(data[0])
    numbers = [float(r[-1]) for r in data[1:]]
    print(min(numbers), max(numbers), sum(v >= float(data[0][-1]) for v in numbers))
    with (whose.initials.ROOT / "meaning/votes-apart.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("trial files weight shared separate difference".split())
        writer.writerows(data)


if __name__ == "__main__":
    main()
