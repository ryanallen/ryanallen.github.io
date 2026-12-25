"""Do repeated strings line up in ordinary books and in nonsense?

    python tools/stack-check.py sources/corpora

Compare with adourish/voynich, STACK.md and src/stacking_run.py at 0a3252b.
"""
from collections import defaultdict
import csv
import html
from itertools import combinations
import random
import re
import unicodedata
import numpy as np
import grid


def german(path, keep_words=False):
    text = path.read_text(encoding="utf8")
    genre = re.search(r"<genre>([PV])</genre>", text)
    columns = re.findall(r'<column [^>]*range="l(\d+)\.\.l(\d+)"', text)
    if not genre or len(columns) < 10:
        return None, []
    pos, words = {}, []
    for i, w in re.findall(r'<tok_dipl id="(\w+)"[^>]*utf="([^"]*)"', text):
        pos[i] = len(words)
        w = unicodedata.normalize("NFD", html.unescape(w).lower())
        words.append("".join(c for c in w if c.isalpha()))
    lines = {}
    for n, span in re.findall(r'<line [^>]*id="l(\d+)"[^>]*range="([^"]+)"', text):
        lo, hi = span.split("..")[0], span.split("..")[-1]
        if lo in pos and hi in pos:
            row = words[pos[lo]:pos[hi]+1]
            lines[int(n)] = [w for w in row if w] if keep_words else "".join(row)
    pages = []
    for a, b in columns:
        first, last = int(a), int(b)
        if 8 <= last-first+1 <= 60 and all(i in lines for i in range(first, last+1)):
            pages.append([lines[i] for i in range(first, last+1)])
    genre = "German prose " if genre[1] == "P" else "German verse "
    return genre+path.stem, pages


def controls():
    for path in sorted((grid.ROOT / "sources/corpora/rem").glob("*.xml")):
        name, pages = german(path)
        if len(pages) >= 10:
            yield name, pages
    for label in ("Random letters", "Fixed opening", "Copy from above"):
        rng = random.Random(171)
        pages = []
        for _ in range(100):
            rows = []
            for k in range(24):
                row = "".join(rng.choices("abcdef", k=40))
                if label == "Fixed opening":
                    row = "badced"+row[6:]
                if label == "Copy from above" and k % 2:
                    row = row[:15]+rows[-1][15:25]+row[25:]
                rows.append(row)
            pages.append(rows)
        yield label, pages


def near(m, n):
    return (min(m, n)+min(m-1, n)+min(m, n-1))/(m*n)


def page(rows, length=6, trim=0):
    size = len(rows)
    assert size >= 2
    places = defaultdict(list)
    for i, line in enumerate(rows):
        for x in range(trim, len(line)-length+1-trim):
            run = line[x:x+length]
            if "?" not in run:
                places[run].append((i, x))
    real = np.zeros((size, size, 2), dtype=np.int64)
    estimated = 0.
    for locs in places.values():
        if len(locs) < 2:
            continue
        for (i, x), (j, y) in combinations(locs, 2):
            if i == j:
                continue
            if j == i+1:
                estimated += near(len(rows[i])-length+1-2*trim, len(rows[j])-length+1-2*trim)
            if abs(x-y) <= 1:
                real[i, j, 0] += 1
                if min(x, y) == trim or rows[i][x-1] != rows[j][y-1] or rows[i][x-1] == "?":
                    real[i, j, 1] += 1
    return real+real.transpose(1, 0, 2), estimated


def result(name, pages, length=6, trim=0):
    rng = np.random.default_rng(171)
    total = np.zeros(2, dtype=int)
    lines = np.zeros(2)
    trials = np.zeros((500, 2), dtype=int)
    moved = 0.
    for rows in pages:
        n = len(rows)
        a = np.arange(n)
        matrix, value = page(rows, length, trim)
        moved += value
        total += matrix[a[:-1], a[1:]].sum(axis=0)
        lines += matrix.sum(axis=(0, 1))/n
        if matrix.any():
            order = rng.permuted(np.tile(a, (len(trials), 1)), axis=1)
            trials += matrix[order[:, :-1], order[:, 1:]].sum(axis=1)
    return [name, len(pages), total[0], f"{moved:.3f}", f"{lines[0]:.3f}",
            sum(trials[:, 0]>=total[0]), total[1], f"{lines[1]:.3f}", sum(trials[:, 1]>=total[1])]


def main():
    m, avg = page(["abcdefghij", "abcdefghij"])
    assert list(m[0, 1]) == [5, 1] and abs(avg-2.6)<1e-10
    assert near(1, 2) == 1 and near(1, 5) == .4
    assert not page(["abcdefghij", "xxabcdefghij"])[0].any()
    out = [result(name, pages) for name, pages in controls()]
    for pre in ("German prose", "German verse", ""):
        sub = [r for r in out if r[0].startswith(pre)]
        print(pre, len(sub), sum(r[2]>float(r[3]) for r in sub),
              sum(r[5]==0 for r in sub), sum(r[8]==0 for r in sub))
    print(*out[-3:], sep="\n")
    with (grid.ROOT / "meaning/stack-check.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("text pages pairs slide lines ties stretches single matches".split())
        writer.writerows(out)


if __name__ == "__main__":
    main()
