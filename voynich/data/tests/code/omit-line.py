"""Try predicting the order after dropping the first or last line of every paragraph.

    python tools/omit-line.py sources/corpora
"""
import csv
import importlib
import random
import statistics

usual = importlib.import_module("usual-line")
order = usual.order


def cut(p, kind):
    if kind == "First":
        return p[1:]
    if kind == "Last":
        return p[:-1]
    return p


def main():
    assert cut([1, 2, 3], "First") == [2, 3]
    assert cut([1, 2, 3], "Last") == [1, 2]
    texts = dict(order.star_texts())
    for key, pages in order.M.cookbooks().items():
        texts[key] = [[(w, start and (i == 0 or page[i-1][1] != k))
                       for i, (w, k, start) in enumerate(page)] for page in pages]
    rows = []
    for name, raw in texts.items():
        base = [[p for p in order.paragraphs(page) if len(p) >= 3] for page in raw]
        for kind in ("Neither", "First", "Last"):
            pages = [[cut(p, kind) for p in page] for page in base]
            (n, score), draw = usual.prepare(pages)
            assert (n, score) == order.scores(order.count(pages))[::2]
            actual = 100*score/n
            size = sum(map(len, pages))
            rows.append([name, size, kind, 0, n, score, f"{actual:.3f}"])
            rng = random.Random(name+kind)
            draws = []
            for i in range(1, 51):
                count, hits = draw(rng, False)
                draws.append(100*hits/count)
                rows.append([name, size, kind, i, count, hits, f"{draws[-1]:.3f}"])
            if not name.startswith("cookbook"):
                print(name, size, kind, n, round(actual, 3), round(statistics.mean(draws), 3),
                      sum(v >= actual for v in draws), flush=True)
    with (order.grid.ROOT / "meaning/omit-line.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("text paragraphs omitted trial pairs points percent".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
