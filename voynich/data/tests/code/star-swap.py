"""Exchange only openings whose two typed copies differ in word spacing alone.

    python tools/star-swap.py sources/corpora
"""
import csv
import importlib
import random
import statistics

same = importlib.import_module("star-same")
order = same.order


def count(items, selected):
    pages = {}
    for i, r in enumerate(items):
        words = r["it" if i in selected else "zl"].split()
        pages.setdefault(r["page"], []).append(same.pieces.prose.fit(words, [6, 6, 6]))
    n, _, hits = order.scores(order.count(list(pages.values())))
    return n, hits


def main():
    with (order.grid.ROOT / "meaning/star-spaces.tsv").open(encoding="utf8") as f:
        items = list(csv.DictReader(f, delimiter="\t"))
    changes = {i for i, r in enumerate(items) if r["it"] != r["zl"]}
    spaces = {i for i in changes if items[i]["comparison"] == "Different spaces alone suffice"}
    assert len(changes) == 55 and len(spaces) == 16
    assert count(items, set()) == (173, 82) and count(items, changes) == (163, 89.5)
    rng = random.Random(158)
    rows = []
    for label, use in [("Neither", set()), ("Spaces only", spaces),
                       ("Other differences", changes-spaces), ("Both", changes)]:
        n, hits = count(items, use)
        scores = []
        for _ in range(100):
            mixed = []
            for r in items:
                words = r["it" if len(mixed) in use else "zl"].split()
                rng.shuffle(words)
                mixed.append(dict(page=r["page"], zl=" ".join(words)))
            k, score = count(mixed, set())
            scores.append(100*score/k)
        rows.append([label, len(use), n, hits, f"{100*hits/n:.3f}", f"{min(scores):.3f}",
                     f"{statistics.mean(scores):.3f}", f"{max(scores):.3f}"])
    with (order.grid.ROOT / "meaning/star-swap.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("group swaps pairs points percent low mean high".split())
        writer.writerows(rows)
    print(*rows, sep="\n")


if __name__ == "__main__":
    main()
