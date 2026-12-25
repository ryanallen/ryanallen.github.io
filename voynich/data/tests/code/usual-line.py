"""Does mixing the words within a paragraph erase a preference for earlier lines?

    python tools/usual-line.py sources/corpora
"""
from collections import Counter, defaultdict
import csv
import importlib
import random
import statistics

import numpy as np

order = importlib.import_module("paragraph-order")


def prepare(pages):
    # Paragraph membership and the number of times each word occurs cannot change.
    # Store only occurrences of pairs which could qualify on two different pages.
    ids = {}
    words, pages_of_words, positions, singles = [], [], [], []
    blocks, possible = [], defaultdict(list)
    for k, page in enumerate(pages):
        for p in page:
            times = Counter(w for line in p for w in line)
            begin = len(words)
            inner, loc = [], []
            for j, line in enumerate(p):
                for i, w in enumerate(line):
                    ix = len(words)
                    if 0 < i < len(line)-1:
                        inner.append(ix)
                    words.append(ids.setdefault(w, len(ids)))
                    positions.append(round(j*1000000/(len(p)-1)))
                    pages_of_words.append(k)
                    if times[w] == 1:
                        singles.append(ix)
                        loc.append(ix)
            blocks.append((list(range(begin, len(words))), inner))
            for a, b in order.combinations(loc, 2):
                possible[tuple(sorted((words[a], words[b])))].append((a, b))
    wanted = [v for v in possible.values() if len({pages_of_words[a] for a, b in v}) >= 2]
    pair, left, right = np.array([(j, a, b) for j, v in enumerate(wanted) for a, b in v]).T
    group = np.array(pages_of_words)
    page_pair = np.unique(pair*len(pages)+group[left], return_inverse=True)[1]
    word = np.array(words)
    page_word = np.unique(word*len(pages)+group, return_inverse=True)[1]
    unique = np.array(singles)

    def other(keys, mask, weights=None):
        return np.bincount(keys[mask], weights=weights, minlength=keys.max()+1)[keys]

    number = other(word, unique) - other(page_word, unique)

    def score(pos):
        pos = np.array(pos)
        diff = pos[right] - pos[left]
        good = diff != 0
        use = good & (other(pair, good) > other(page_pair, good))
        line = other(word, unique, pos[unique]) - other(page_word, unique, pos[unique])
        a, b = left[use], right[use]
        prediction = line[b]*number[a] - line[a]*number[b]
        points = (np.sign(prediction)*np.sign(diff[use])+1)/2
        return len(a), float(points.sum())

    def draw(rng, fix):
        mixed = positions.copy()
        for block in blocks:
            ix = block[fix]
            values = [positions[i] for i in ix]
            rng.shuffle(values)
            for i, v in zip(ix, values):
                mixed[i] = v
        return score(mixed)
    return score(positions), draw


def main():
    rows = []
    texts = dict(order.star_texts())
    for key, pages in order.M.cookbooks().items():
        texts[key] = [[(w, start and (i == 0 or page[i-1][1] != k))
                       for i, (w, k, start) in enumerate(page)] for page in pages]
    for name, raw in texts.items():
        pages = [order.paragraphs(page) for page in raw]
        (n, score), draw = prepare(pages)
        assert (n, score) == order.scores(order.count(pages))[::2]
        rows.append([name, "Original", 0, n, score, f"{100*score/n:.3f}"])
        for fix, label in enumerate(["All words", "Keep both ends"]):
            rng = random.Random(name+label)
            x = []
            for i in range(100):
                count, hits = draw(rng, fix)
                x.append(100*hits/count)
                rows.append([name, label, i+1, count, hits, f"{x[-1]:.3f}"])
            print(name, label, *[round(v, 3) for v in (100*score/n, min(x), statistics.mean(x), max(x))],
                  sum(v >= 100*score/n for v in x), flush=True)
    with (order.grid.ROOT / "meaning/usual-line.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("text mix trial pairs points percent".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
