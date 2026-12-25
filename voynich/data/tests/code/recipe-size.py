"""How often can a sample from a longer recipe file score as low as a short one?

    python tools/recipe-size.py sources/corpora
"""
import csv
import importlib
import random

lines = importlib.import_module("recipe-lines")
order = lines.usual.order
root = lines.nim.ROOT


def sample(pages, n, p, rng):
    selected = rng.sample(range(len(pages)), p)
    if sum(len(pages[i]) for i in selected) < n:
        return None
    subset, rest = [], []
    for i in selected:
        options = list(range(len(pages[i])))
        rng.shuffle(options)
        subset.append((i, options.pop()))
        rest.extend((i, j) for j in options)
    subset += rng.sample(rest, n-p)
    return tuple(sorted(subset))


def main():
    with (root / "meaning/recipe-lines.tsv").open(encoding="utf8") as src:
        books = {r["book"]: r for r in csv.DictReader(src, delimiter="\t")
                 if r["version"] == "Without heading" and r["skip"] == "Yes"}
    rows = []
    for key, book in books.items():
        pages = [[item[1][1:] for item in page] for page in
                 lines.recipes(root / f"sources/corpora/corema/{key.lower()}.xml")]
        assert len(pages) == int(book["pages"])
        for target in ("SB3", "N1"):
            ref = books[target]
            n, p, pairs = map(int, (ref["entries"], ref["pages"], ref["pairs"]))
            if int(book["entries"]) <= n:
                continue
            capacities = sorted(map(len, pages), reverse=True)
            fewest = next(i for i in range(1, len(pages)+1) if sum(capacities[:i]) >= n)
            p = min(len(pages), max(p, fewest))
            rng, used, draws = random.Random(key+target), set(), []
            noise = random.Random("mix"+key+target)
            for attempt in range(22000):
                if attempt < 20000:
                    ids = sample(pages, n, p, rng)
                else:
                    ranked = list(range(len(pages)))
                    rng.shuffle(ranked)
                    ranked.sort(key=lambda i: -len(pages[i]))
                    take = ranked[:p]
                    pick = sample([pages[i] for i in take], n, p, rng)
                    ids = tuple(sorted((take[i], j) for i, j in pick))
                if not ids or ids in used:
                    continue
                used.add(ids)
                piece = {}
                for i, j in ids:
                    piece.setdefault(i, []).append(pages[i][j])
                assert len(piece) == p and len(ids) == n
                total, _, points = order.scores(order.count(list(piece.values())))
                if total:
                    fake = None
                    if 10*abs(total-pairs) <= pairs:
                        mixed = []
                        for page in piece.values():
                            mixed.append([])
                            for para in page:
                                words = [w for line in para for w in line]
                                noise.shuffle(words)
                                mixed[-1].append([[words.pop() for _ in line] for line in para])
                        k, _, value = order.scores(order.count(mixed))
                        if k:
                            fake = value*pairs <= float(ref["points"])*k
                    draws.append((total, points, fake))
                if len(draws) >= 100:
                    break
            # Count only samples within 10 percent of the comparison count.
            close = [(k, v) for k, v, _ in draws if 10*abs(k-pairs) <= pairs]
            low = sum(v*pairs <= float(ref["points"])*k for k, v in close)
            nearest = min((k for k, _, _ in draws), key=lambda k: abs(k-pairs), default="")
            fake = [f for _, _, f in draws if f is not None]
            assert len(fake) == len(close)
            rows.append([target, key, p, len(draws), len(close), nearest, low if close else "",
                         sum(fake) if fake else "",
                         f"{100*low/len(close):.1f}" if close else "",
                         f"{min(100*v/k for k,v in close):.2f}" if close else ""])
    with (root / "meaning/recipe-size.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("target book pages draws close nearest low fake percent lowest".split())
        writer.writerows(rows)
    for target in ("SB3", "N1"):
        all_rows = [r for r in rows if r[0] == target]
        print(target, len(all_rows), sum(bool(r[4]) for r in all_rows),
              sum(bool(r[6]) for r in all_rows), sum(bool(r[7]) for r in all_rows))


if __name__ == "__main__":
    main()
