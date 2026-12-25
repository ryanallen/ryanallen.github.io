"""Compare a guess from the words on either side with dictionary entries in ReF."""
from collections import Counter, defaultdict
import csv
import importlib
import random
import unicodedata

initials = importlib.import_module("note-initials")
test = importlib.import_module("plant-neighbors")


def compare(path):
    words, ids = [], defaultdict(set)
    for head, body in initials.RECORD.findall(path.read_text(encoding="utf8")):
        match = initials.FORM.search(head)
        if not match:
            continue
        word = unicodedata.normalize("NFC", match[1].lower().replace("ſ", "s"))
        if word.isalpha():
            words.append(word)
            entry = initials.ENTRY.search(body)
            if entry:
                ids[word].add(entry[1])
    counts = Counter(words)
    ctx = test.neighbors([words[i:i+200] for i in range(0, len(words), 200)])
    for (i, j, _), pairs in test.families(ctx).items():
        for a, b in pairs:
            if len(ids[a]) != 1 or len(ids[b]) != 1:
                continue
            group = (path.stem, i+j, counts[a].bit_length(), counts[b].bit_length())
            yield group, (ids[a] == ids[b], test.shared(ctx[a], ctx[b]))


def summary(label, groups):
    rng = random.Random(label)
    totals = Counter(item for group in groups for item in group)
    same = sum(n for (s, _), n in totals.items() if s)
    other = sum(totals.values()) - same
    hits = totals[True, True]
    mixed = [0]*100
    for group in groups:
        n = sum(s for s, h in group)
        values = [h for s, h in group]
        if not n or not any(values):
            continue
        for i in range(len(mixed)):
            mixed[i] += sum(rng.sample(values, n))
    return [label, same, hits, other, totals[False, True], min(mixed), max(mixed)]


def main():
    assert summary("test", [[(True, True), (False, False)]])[1:] == [1, 1, 1, 0, 0, 1]
    grouped = defaultdict(list)
    for path in sorted(p for d in ("ref-mlu", "ref-rub") for p in (initials.SOURCE / d).glob("*.xml")):
        for key, item in compare(path):
            grouped[key].append(item)
    rows = []
    for label, pb in [("All initials", False), ("Only p and b", True)]:
        groups = [v for k, v in grouped.items() if not pb or k[1] == "bp"]
        matched = [g for g in groups if len({s for s, h in g}) == 2]
        rows.append(summary(label, [[item for g in groups for item in g]]))
        rows.append(summary(label + ", matched", matched))
    with (initials.ROOT / "meaning/note-neighbors.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("group same hits different matches low high".split())
        writer.writerows(rows)
    for row in rows:
        print(*row)


if __name__ == "__main__":
    main()
