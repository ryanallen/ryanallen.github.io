"""Do two words recur in the same order on different lines of a paragraph?

    python tools/paragraph-order.py sources/corpora
"""
from collections import Counter, defaultdict
import csv
import importlib
from itertools import combinations
import mmap
import random
import re
import statistics

import grid
M = importlib.import_module("middles")


def star_texts():
    work = {q["page"]: q for q in grid.read_tsv(grid.HOLDOUT)
            if q["set"] == "development" and q["section"] == "S"}
    zl, it = [], []
    with (grid.ROOT / "sources/voynich-nu/data/IT2a-n.txt").open("rb") as source:
        with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
            for key, meta in sorted(work.items()):
                assert meta["set"] == "development"
                text = (grid.TEXT / (key + ".txt")).read_text(encoding="utf8")
                lines = grid.read_page(key, text, meta)
                zl.append([(grid.words_of(l["body"], False), l["start"]) for l in lines
                           if l["unit"] == "P" and not l["sequence"] and l["body"]])
                # Select only working loci before extracting any text from this combined file.
                prefix = rb"(?m)^<" + re.escape(key.encode()) + rb"\.[^,>\r\n]+,[^>\r\n]{0,2}P[^>\r\n]*>[^\r\n]*"
                page = []
                for match in re.finditer(prefix, data):
                    raw = match[0].decode("utf8").split(">", 1)[1]
                    words = grid.words_of(grid.clean(raw), False)
                    if words:
                        page.append((words, "<%>" in raw))
                it.append(page)
    assert any(zl) and [bool(p) for p in zl] == [bool(p) for p in it]
    active = {k for k, p in zip(sorted(work), zl) if p}
    yield "Voynich (ZL)", zl
    yield "Voynich (IT)", it
    for i, name in enumerate(M.FAKES, 1):
        pages, starts = M.B.read(name)
        labels = list(M.fake(name))
        assert len(pages) == len(labels) and active <= set(labels)
        yield f"Quim Quadrada’s fake {i}", [list(zip(p, s)) for k, p, s in zip(labels, pages, starts) if k in active]


def paragraphs(page):
    parts = []
    for words, start in page:
        if start:
            parts.append([])
        if parts and words:
            parts[-1].append(words)
    return [p for p in parts if len(p) >= 2]


def count(pages, rng=None):
    bins = defaultdict(list)
    for page in pages:
        for p in page:
            for i, line in enumerate(p):
                bins[len(p), i].extend(line)
    if rng:
        for group in bins.values():
            rng.shuffle(group)
    result = []
    for page in pages:
        pairs, total, place = Counter(), Counter(), Counter()
        for p in page:
            seq = []
            for i, line in enumerate(p):
                group = bins[len(p), i]
                seq.extend((w, i) for w in ([group.pop() for _ in line] if rng else line))
            times = Counter(w for w, _ in seq)
            singles = [(w, i) for w, i in seq if times[w] == 1]
            for w, i in singles:
                total[w] += 1
                place[w] += round(i*1000000/(len(p)-1))
            pairs.update((a, b) for (a, i), (b, j) in combinations(singles, 2) if i != j)
        result.append((pairs, total, place))
    return result


def scores(counts):
    pairs, total, place = Counter(), Counter(), Counter()
    for pp, tt, pos in counts:
        pairs.update(pp)
        total.update(tt)
        place.update(pos)
    n = first = position = 0
    for pp, tt, pos in counts:
        for (a, b), amount in pp.items():
            same = pairs[a, b] - amount
            reverse = pairs[b, a] - pp[b, a]
            if not same + reverse:
                continue
            left = (place[a]-pos[a])*(total[b]-tt[b])
            right = (place[b]-pos[b])*(total[a]-tt[a])
            n += amount
            first += amount*((same > reverse) + .5*(same == reverse))
            position += amount*((left < right) + .5*(left == right))
    return n, first, position


def main():
    toy = [[[["a"], ["b"]]]]*2
    assert scores(count(toy)) == (2, 2, 2)
    assert scores(count(toy[:1])) == (0, 0, 0)
    assert scores(count(toy[:1]+[[[["b"], ["a"]]]])) == (2, 0, 0)
    assert scores(count([[[["a", "a"], ["b"]]]]*2)) == (0, 0, 0)
    texts = dict(star_texts())
    for key, pages in M.cookbooks().items():
        texts[key] = [[(w, start and (i == 0 or page[i-1][1] != k))
                       for i, (w, k, start) in enumerate(page)] for page in pages]
    rows = []
    for name, raw in texts.items():
        pages = [paragraphs(page) for page in raw]
        rng = random.Random(name)
        gaps = []
        for t in range(51):
            n, pair, pos = scores(count(pages, rng if t else None))
            if not n:
                break
            gap = 100*(pair-pos)/n
            rows.append([name, t or "Original", n, pair, pos, f"{gap:.2f}"])
            gaps.append(gap)
        if len(gaps) > 1:
            print(name, rows[-len(gaps)][2:], round(statistics.mean(gaps[1:]), 2),
                  sum(x >= gaps[0] for x in gaps[1:]), flush=True)
    with (grid.ROOT / "meaning/paragraph-order.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("text trial pairs order position gap".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
