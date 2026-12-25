"""Restrict the opening comparison to paragraphs shared by the two typed copies.

    python tools/star-same.py sources/corpora
"""
import csv
import importlib
import random
import statistics

pieces = importlib.import_module("star-pieces")
order = pieces.order


def openings(raw):
    pages = []
    for page in raw:
        starts = [i for i, (_, start) in enumerate(page) if start]
        paragraphs = {}
        for i, j in zip(starts, starts[1:]+[len(page)]):
            words = [w for line, _ in page[i:j] for w in line]
            if j-i >= 2 and len(words) >= 36:
                paragraphs[i] = (j, words[:18])
        pages.append(paragraphs)
    return pages


def main():
    (z, first), (t, second) = list(order.star_texts())[:2]
    assert [len(p) for p in first] == [len(p) for p in second]
    a, b = openings(first), openings(second)
    rows = []
    for kind in ("All", "Same start", "Same start and end", "Same first 18 words"):
        for name, x, y in [(z, a, b), (t, b, a)]:
            pages = []
            for p, q in zip(x, y):
                selected = []
                for i, (end, words) in p.items():
                    if kind != "All":
                        if i not in q:
                            continue
                        if kind != "Same start" and end != q[i][0]:
                            continue
                        if kind == "Same first 18 words" and words != q[i][1]:
                            continue
                    selected.append(pieces.prose.fit(words, [6, 6, 6]))
                pages.append(selected)
            size = sum(map(len, pages))
            n, _, hits = order.scores(order.count(pages))
            if not n:
                rows.append([kind, name, size, n, "", "", "", "", ""])
                continue
            original, draw = pieces.usual.prepare(pages)
            assert original == (n, hits)
            rng = random.Random(kind)
            mixes = [100*v/k for k,v in (draw(rng, False) for _ in range(100)) if k]
            assert len(mixes) == 100
            rows.append([kind, name, size, n, hits, f"{100*hits/n:.3f}", f"{min(mixes):.3f}",
                         f"{statistics.mean(mixes):.3f}", f"{max(mixes):.3f}"])
    assert rows[-2][2:] == rows[-1][2:]
    assert [q[3:5] for q in rows[:2]] == [[219, 107], [258, 148]]
    with (order.grid.ROOT / "meaning/star-same.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("sample text paragraphs pairs points percent low mean high".split())
        writer.writerows(rows)
    for row in rows:
        print(*row)


if __name__ == "__main__":
    main()
