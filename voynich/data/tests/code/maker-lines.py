"""Measure repeated stretches in the browser's fake books and the working pages.

    python tools/maker-lines.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import re
import statistics

share = importlib.import_module("stack-share")
edge = share.edge
grid = edge.grid


def working():
    meta = {r["page"]: r for r in grid.read_tsv(grid.HOLDOUT)
            if r["set"] == "development" and r["currier"] in ("A", "B")}
    raw = defaultdict(list)
    for row in grid.read_voynich():
        key = row["page"]
        if key in meta and row["unit"] == "P" and not row["sequence"] and edge.signs(row):
            raw[key].append(edge.signs(row))
    return {k: meta[k]["currier"] for k in sorted(raw) if len(raw[k]) >= 2}, raw


def made(path, use):
    raw = defaultdict(list)
    with path.open(encoding="utf8") as src:
        for row in src:
            key = row[1:].partition(".")[0]
            if key not in use:
                continue
            for line in grid.read_page(key, row, {}):
                if line["unit"] == "P" and not line["sequence"] and edge.signs(line):
                    raw[key].append(edge.signs(line))
    return raw


def measure(name, style, pages):
    counts = [share.places(p) for p in pages]
    n = sum(len(p)-1 for p in pages)
    a, b, c, d = map(int, map(sum, zip(*counts)))
    return [name, style, len(pages), n, a, b, c, d, *[f"{v:.3f}" for v in
            (100*a/n, 100*b/a, 100*d/c, 100*b/n)]]


def main():
    use, real = working()
    folder = grid.ROOT / "sources/controls"
    books = {"Voynich (ZL)": real}
    for i in range(1, 6):
        books[f"Quim Quadrada {i}"] = made(
            folder / f"quimqu-skribe/repo/scribe/manuscript_out/scribe_seed{i}.txt", use)
    for i in range(16):
        books[f"My fake {i+1}"] = made(folder / f"web-fakes/web_{i}.txt", use)
    data = []
    for style in "AB":
        group = [k for k in use if use[k] == style and all(len(b[k]) >= 2 for b in books.values())]
        rows = [measure(name, style, [book[k] for k in group]) for name, book in books.items()]
        print(rows[0], flush=True)
        for lo, hi in [(1, 6), (6, 22)]:
            for col in range(8, 12):
                vals = [float(r[col]) for r in rows[lo:hi]]
                print(lo, col, min(vals), statistics.mean(vals), max(vals))
        data.extend(rows)
    with (grid.ROOT / "meaning/maker-lines.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("text style pages lines repeats aligned far far_same rate percent later per100".split())
        writer.writerows(data)


if __name__ == "__main__":
    main()
