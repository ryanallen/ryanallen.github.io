"""Compare equal passages within the same long recipes with and without the heading.

    python tools/recipe-pieces.py sources/corpora
"""
import csv
import importlib
import random
import statistics

recipes = importlib.import_module("recipe-lines")
root = recipes.nim.ROOT
usual = recipes.usual


def passages(item, rng):
    full, body = ([w for line in section for w in line] for section in item)
    if len(body) < 36:
        return None
    i = rng.randrange(1, len(body)-18)
    return [full[:18], body[:18], body[i:i+18], body[-18:]]


def main():
    rows = []
    for path in sorted((root / "sources/corpora/corema").glob("*.xml")):
        rng = random.Random(path.stem)
        entries = [[part for item in page if (part := passages(item, rng))]
                   for page in recipes.recipes(path)]
        entries = [p for p in entries if p]
        n = sum(map(len, entries))
        if n < 20 or len(entries) < 3:
            continue
        for j, label in enumerate(("Heading", "First instruction", "Inside", "End")):
            pages = [[[parts[j][i:i+6] for i in range(0, 18, 6)] for parts in page] for page in entries]
            assert all([len(line) for line in p] == [6, 6, 6] for page in pages for p in page)
            (pairs, hits), draw = usual.prepare(pages)
            assert (pairs, hits) == usual.order.scores(usual.order.count(pages))[::2]
            mixed = [100*x/k for k, x in (draw(rng, False) for _ in range(50)) if k]
            actual = 100*hits/pairs
            rows.append([path.stem.upper(), n, label, pairs, hits, f"{actual:.3f}",
                         f"{min(mixed):.3f}", f"{statistics.mean(mixed):.3f}", f"{max(mixed):.3f}"])
    with (root / "meaning/recipe-pieces.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("file entries part pairs points percent low mean high".split())
        writer.writerows(rows)
    print(len(rows)//4, sum(r[1] for r in rows[::4]))
    for j in range(4):
        sub = rows[j::4]
        print(sub[0][2], statistics.median(float(r[5]) for r in sub),
              sum(float(r[5]) > float(r[8]) for r in sub), min(r[3] for r in sub))
    print("lower inside", sum(float(r[5]) > float(s[5]) for r, s in zip(rows[1::4], rows[2::4])))


if __name__ == "__main__":
    main()
