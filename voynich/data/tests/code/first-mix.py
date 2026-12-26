"""Compare repeated spellings after giving two books the same mix of opening words by shape."""
from collections import Counter, defaultdict
import csv
import importlib

import grid
import numpy as np

unused = importlib.import_module("first-unused")
once = unused.once


def groups(words, starts, rule):
    counts = Counter(words.values())
    result = defaultdict(list)
    for k in sorted(starts):
        first, length = unused.shape(words[k])
        group = {"Length": length, "First": first, "Both": (first, length)}[rule]
        result[group].append(counts[words[k]] == 1)
    return result


def compare(book, fake):
    shared = sorted(book.keys() & fake.keys())
    sizes = np.array([[len(b[k]) for k in shared] for b in (book, fake)])
    rates = np.array([[np.mean(b[k]) for k in shared] for b in (book, fake)])
    n, m = sizes.sum(axis=1)
    (real, adjusted_fake), (adjusted_real, target) = 100 * sizes @ rates.T / sizes.sum(axis=1, keepdims=True)
    return n, m, real, target, real-target, adjusted_fake, real-adjusted_fake, adjusted_real, adjusted_real-target


def rows():
    books = dict(once.books())
    tables = {k: dict(once.positions(b)) for k, b in books.items()}
    keep = set.intersection(*(set(b) for b in tables.values()))
    starts = {k for k in keep if not k[2] and books["Book"][k[:2]][0]}
    assert len(keep) == 25209 and len(starts) == 543
    for rule in ("Length", "First", "Both"):
        book = groups(tables["Book"], starts, rule)
        assert np.allclose(compare(book, book)[4::2], 0)
        for name, words in tables.items():
            if name == "Book":
                continue
            fake = groups(words, starts, rule)
            result = compare(book, fake)
            back = compare(fake, book)
            assert np.allclose(result[6], -back[8]) and np.allclose(result[8], -back[6])
            yield [name, rule, *result]


if __name__ == "__main__":
    assert np.allclose(compare({1:[1,1],2:[0]}, {1:[1],2:[0,0]})[6::2], 0)
    data = list(rows())
    with (grid.ROOT / "meaning/first-mix.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("fake rule book_n fake_n real target gap new_fake left new_real reverse".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    for rule in ("Length", "First", "Both"):
        for group in ("Writer", "Quadrada"):
            values = np.array([r[2:] for r in data if r[1] == rule and r[0].startswith(group)])
            print(rule, group, values.mean(axis=0).round(3), values[:,6].min(), values[:,6].max())
