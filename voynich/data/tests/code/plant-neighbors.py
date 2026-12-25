"""Test spelling pairs using nearby words in readable books and fakes."""
from collections import defaultdict
import csv
import importlib
from itertools import combinations

plants = importlib.import_module("plant-endings")


def neighbors(chapters):
    result = defaultdict(lambda: defaultdict(set))
    for page, words in enumerate(chapters):
        for i, word in enumerate(words):
            if len(word) < 4:
                continue
            context = result[word]
            if i:
                context[-1, words[i-1]].add(page)
            if i+1 < len(words):
                context[1, words[i+1]].add(page)
    return result


def shared(a, b):
    return any(len(a[k] | b[k]) > 1 for k in a.keys() & b.keys())


def families(context):
    endings = defaultdict(list)
    for word in sorted(context):
        endings[word[1:]].append(word)
    groups = defaultdict(list)
    for variants in endings.values():
        for a, b in combinations(variants, 2):
            groups[a[0], b[0], len(a)].append((a, b))
    return groups


def measure(name, chapters):
    context = neighbors(chapters)
    hits = total = 0
    expected = 0.0
    for pairs in families(context).values():
        if len(pairs) < 2:
            continue
        total += len(pairs)
        for a, b in pairs:
            hits += shared(context[a], context[b])
            expected += sum(shared(context[a], context[c]) for _, c in pairs
                            if b != c) / (len(pairs) - 1)
    return [name, total, hits, f"{expected:.2f}",
            f"{100*(hits-expected)/total:.2f}" if total else ""]


if __name__ == "__main__":
    sample = [["x", "beam", "y", "bear"], ["x", "peam", "y", "pear"]]
    assert measure("same side", sample)[1:] == [2, 2, "0.00", "100.00"]
    assert measure("same page", [sum(sample, [])])[2] == 0
    assert measure("traded", [sample[0], ["y", "peam", "x", "pear"]])[4] == "-100.00"
    assert not shared({(-1, "x"): {1}}, {(1, "x"): {2}})
    rows = [measure(name, chapters) for name, chapters in
            importlib.import_module("plant-middles").controls()]
    with (plants.ROOT / "meaning/plant-neighbors.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(["book", "eligible", "shared", "expected", "lead"])
        writer.writerows(rows)
    print(rows[:2])
    print("Fakes with no eligible pairs:", sum(not row[1] for row in rows[2:]))
    print("Highest fake:", max(rows[2:], key=lambda r: float(r[4] or "-inf")))
