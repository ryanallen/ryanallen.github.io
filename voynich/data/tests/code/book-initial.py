"""Can spellings of other words in a file predict the first letter?

    python tools/book-initial.py sources/corpora
"""
from collections import Counter, defaultdict
import csv
import importlib
import random
import unicodedata

initials = importlib.import_module("note-initials")


def read():
    counts = defaultdict(Counter)
    for path in sorted(p for d in ("ref-mlu", "ref-rub") for p in (initials.SOURCE / d).glob("*.xml")):
        for head, body in initials.RECORD.findall(path.read_text(encoding="utf8")):
            m, entry = initials.FORM.search(head), initials.ENTRY.search(body)
            if m and entry:
                w = unicodedata.normalize("NFC", m[1].lower().replace("ſ", "s"))
                if len(w) >= 4 and w.isalpha():
                    counts[entry[1], w[1:]][path.stem, w[0]] += 1
    return counts


def families(counts, a, b):
    for (entry, tail), group in sorted(counts.items()):
        if not {a, b} <= {c for doc, c in group}:
            continue
        rows = [(doc, group[doc, a]-group[doc, b]) for doc in sorted({doc for doc, _ in group})]
        votes = [(doc, 1 if d > 0 else -1) for doc, d in rows if d]
        if len(set(v for doc, v in votes)) == 2:
            yield entry, votes


def guess(groups, rng=None):
    total, by_entry = Counter(), Counter()
    items = []
    for entry, rows in groups:
        values = [v for doc, v in rows]
        if rng:
            rng.shuffle(values)
        for (doc, _), v in zip(rows, values):
            total[doc] += v
            by_entry[doc, entry] += v
            items.append((doc, entry, v))
    hits, n = Counter(), Counter()
    files = set()
    entries = defaultdict(set)
    for doc, entry, v in items:
        entries[doc].add(entry)
    for doc, entry, v in items:
        if len(entries[doc]) < 2:
            continue
        files.add(doc)
        val = v*(total[doc]-by_entry[doc, entry])
        hits[v] += (val > 0) + .5*(val == 0)
        n[v] += 1
    rate = 50*(hits[1]/n[1]+hits[-1]/n[-1]) if n[1]*n[-1] else None
    return [len(files), n[1], hits[1], n[-1], hits[-1], rate]


def main():
    two = [(1, [("x", 1), ("y", -1)]), (2, [("x", 1), ("y", -1)])]
    assert guess(two)[-1] == 100
    assert guess(two[:1]*2)[-1] is None
    assert abs(guess(two+[(3, [("x", -1), ("y", 1)])])[-1]-100/3) < 1e-9
    counts = read()
    rows = []
    for a, b in initials.PAIRS:
        groups = list(families(counts, a, b))
        rng = random.Random(a+b)
        for t in range(101):
            result = guess(groups, rng if t else None)
            rate = result.pop()
            rows.append([a+"/"+b, len(groups), t, *result,
                         f"{rate:.3f}" if rate is not None else "Too few examples"])
            if rate is None:
                break
        block = [r for r in rows if r[0] == a+"/"+b]
        print(block[0], min(float(r[-1]) for r in block[1:]) if len(block)>1 else "-",
              max(float(r[-1]) for r in block[1:]) if len(block)>1 else "-")
    with (initials.ROOT / "meaning/book-initial.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("pair groups trial files first first_hits second second_hits right".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
