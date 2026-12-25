"""Count matches by sign number, keeping paragraph starts and similar line lengths together.

    python tools/stack-edges.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import re
import numpy as np

stack = importlib.import_module("stack-check")
grid = stack.grid


def signs(line):
    return tuple(g for w in grid.words_of(line["body"], False)
                 for g in re.findall(r"c[ktpf]h|[cs]h|@\d+|.", w))


def pages():
    meta = {r["page"]: r for r in grid.read_tsv(grid.HOLDOUT)
            if r["set"] == "development" and r["currier"] in ("A", "B")}
    originals = defaultdict(list)
    for key, r in sorted(meta.items()):
        text = (grid.TEXT / (key+".txt")).read_text(encoding="utf8")
        for line in grid.read_page(key, text, r):
            if line["unit"] == "P" and not line["sequence"] and signs(line):
                originals[key].append((signs(line), line["start"]))
    base = {k for k in originals if len(originals[k]) >= 2}
    books = {"Voynich (ZL)": originals}
    folder = grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out"
    for i in range(1, 6):
        book = defaultdict(list)
        with (folder / f"scribe_seed{i}.txt").open(encoding="utf8") as src:
            for row in src:
                key = row[1:].partition(".")[0]
                if key in base:
                    for line in grid.read_page(key, row, meta[key]):
                        if line["unit"] == "P" and not line["sequence"] and signs(line):
                            book[key].append((signs(line), line["start"]))
        books[f"Quim Quadrada’s fake {i}"] = book
    use = sorted(k for k in base if all(len(b[k]) >= 2 for b in books.values()))
    assert use and set(use) <= base
    for name, book in books.items():
        for style in ("A", "B"):
            chosen = [k for k in use if meta[k]["currier"] == style]
            assert chosen
            yield name, style, [book[k] for k in chosen]


def measure(name, style, pages, trim, matched, length=6):
    rng = np.random.default_rng(172)
    totals = np.zeros((501, 2), dtype=np.int64)
    positions = 0.
    changing = 0
    for page in pages:
        n = len(page)
        index = np.tile(np.arange(n), (501, 1))
        bins = defaultdict(list)
        for i, (line, start) in enumerate(page):
            bins[(start, len(line)//10) if matched else ()].append(i)
        for group in bins.values():
            if len(group) > 1:
                index[1:, group] = rng.permuted(index[1:, group], axis=1)
        matrix, expected = stack.page([l for l, start in page], length, trim)
        positions += expected
        out = matrix[index[:, :-1], index[:, 1:]].sum(axis=1)
        changing += int(np.ptp(out[:, 1])>0)
        totals += out
    return [name, style, len(pages), length, trim, "Similar lines" if matched else "Any lines",
            totals[0, 0], f"{positions:.3f}", f"{totals[1:, 0].mean():.3f}",
            sum(totals[1:, 0] >= totals[0, 0]), totals[0, 1], f"{totals[1:, 1].mean():.3f}",
            sum(totals[1:, 1] >= totals[0, 1]), changing]


def main():
    data = []
    assert signs({"body":"ch.sh.cth.ckh.cph.cfh"}) == ("ch","sh","cth","ckh","cph","cfh")
    for name, style, p in pages():
        for trim in (0, 1, 6):
            for matched in (False, True):
                row = measure(name, style, p, trim, matched)
                data.append(row)
                if name.startswith("Voynich") or (matched and trim == 1):
                    print(*row, flush=True)
    with (grid.ROOT / "meaning/stack-edges.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("text style pages size trim swap pairs slide lines ties stretches single matches changing".split())
        writer.writerows(data)


if __name__ == "__main__":
    main()
