"""Check shared words in the middle of chapters in readable and invented books."""
import csv
import importlib
import random
from collections import Counter

plants = importlib.import_module("plant-endings")
N = plants.N


def fourth_try(name, chapters):
    eligible = [c for c in chapters if len(c) >= 2*N]
    rng = random.Random("third " + name)
    for _ in range(4):
        results = []
        for page in eligible:
            copy = page.copy()
            if rng.randrange(3) == 0:
                word = rng.choice(page[:N])
                copy[-N+rng.randrange(N)] = word
            results.append(copy)
    assert sum(p != q for p, q in zip(eligible, results)) == 33
    assert f"{plants.score([(c[:N], c[-N:]) for c in results]):.1f}" == "65.9"
    return results


def measure(name, chapters):
    chapters = [c for c in chapters if len(c) >= 3*N]
    n = len(chapters)
    assert n > 1
    mids, shared = [], []
    for c in chapters:
        start = (len(c)-N)//2
        mids.append(set(c[start:start+N]))
        shared.append(set(c[:N]) & set(c[-N:]))
    counts = Counter(w for mid in mids for w in mid)
    total = sum(map(len, shared))
    own = sum(len(a & b) for a, b in zip(mids, shared))
    elsewhere = sum(counts[w] for s in shared for w in s) - own
    assert elsewhere == sum(len(a & b) for i, a in enumerate(mids)
                            for j, b in enumerate(shared) if i != j)
    baseline = elsewhere / (n - 1)
    return [name, n, total, own, f"{baseline:.2f}",
            f"{100*(own-baseline)/total:.2f}" if total else ""]


def controls():
    yield from plants.herbals()
    for name, chapters in plants.fakes(plants.plants()):
        yield name, chapters
        if name == "Quim Quadrada 5, first spelling style":
            yield "Quim Quadrada 5, first style with copying on try 4", fourth_try(name, chapters)


if __name__ == "__main__":
    assert measure("own", [["a"]*60, ["b"]*60])[2:] == [2, 2, "0.00", "100.00"]
    assert measure("both", [["a"]*60, ["a"]*60])[2:] == [2, 2, "2.00", "0.00"]
    rows = [measure(*book) for book in controls()]
    with (plants.ROOT / "meaning/plant-middles.tsv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow("text pages shared own elsewhere extra".split())
        writer.writerows(rows)
    for row in rows:
        print(*row)
