"""Predict the order of neighboring words from their order on other pages.

    python tools/which-first.py sources/corpora
"""
from collections import Counter, defaultdict
import csv
import importlib
import random
import statistics

prose = importlib.import_module("prose-lines")
order = prose.order


def books():
    texts = dict(order.star_texts())
    layout = [[len(w) for w, _ in p] for p in texts["Voynich (ZL)"]]
    size = sum(map(sum, layout))
    for name, pages in texts.items():
        yield name, [[w[1:-1] for w, _ in p if len(w) >= 4] for p in pages]
    pool = {"Kafka": [w for paragraph in prose.paragraphs() for w in paragraph]}
    for name, pages in order.M.cookbooks().items():
        pool[name] = [w for p in pages for line, _, _ in p for w in line]
    for name, words in pool.items():
        if len(words) >= size:
            it = iter(words)
            pages = [[[next(it) for _ in range(n)] for n in p] for p in layout]
            yield name, [[line[1:-1] for line in p if len(line) >= 4] for p in pages]


def score(pages):
    total = Counter()
    rows = []
    for p in pages:
        row = Counter((a, b) for line in p for a, b in zip(line, line[1:]) if a != b)
        total.update(row)
        rows.append(row)
    count = points = 0
    for row in rows:
        for (a, b), n in row.items():
            f, r = total[a, b]-n, total[b, a]-row[b, a]
            if f+r:
                points += n*((f > r) + .5*(f == r))
                count += n
    return count, points


def slots(pages):
    groups = defaultdict(list)
    for i, p in enumerate(pages):
        for j, line in enumerate(p):
            for k, w in enumerate(line):
                groups[i, w[0], w[-1]].append((i, j, k))
    return [group for group in groups.values() if len(group) > 1]


def mix(pages, groups, rng):
    result = [[line.copy() for line in p] for p in pages]
    moved = 0
    for group in groups:
        items = [pages[i][j][k] for i, j, k in group]
        rng.shuffle(items)
        for w, (i, j, k) in zip(items, group):
            result[i][j][k] = w
            moved += w != pages[i][j][k]
    return result, moved


def main():
    ab = [["a", "b"]]
    ba = [["b", "a"]]
    assert score([ab, ab]) == (2, 2)
    assert score([ab, ba]) == (2, 0)
    assert score([ab+ba]) == (0, 0)
    assert score([ab, ab, ba]) == (3, 1)
    assert score([[["a", "a"]]]*2) == (0, 0)
    data = []
    for name, pages in books():
        rng = random.Random(name)
        groups = slots(pages)
        n, pts = score(pages)
        size = sum(len(line) for p in pages for line in p)
        original = 100*pts/n
        rates, moved = [], []
        for t in range(100):
            alt, changes = mix(pages, groups, rng)
            if not t:
                for p, q in zip(pages, alt):
                    assert Counter(sum(p, [])) == Counter(sum(q, []))
                    for a, b in zip(p, q):
                        assert [(w[0], w[-1]) for w in a] == [(w[0], w[-1]) for w in b]
            m, hits = score(alt)
            rates.append(100*hits/m)
            moved.append(100*changes/size)
        mean = statistics.mean(rates)
        data.append([name, size, n, pts, *[f"{v:.3f}" for v in
                     (original, statistics.mean(moved), min(rates), mean, max(rates), original-mean)],
                     sum(v >= original for v in rates)])
        print(data[-1], flush=True)
    with (order.grid.ROOT / "meaning/which-first.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("text words pairs points right moved low mean high gap matches".split())
        writer.writerows(data)


if __name__ == "__main__":
    main()
