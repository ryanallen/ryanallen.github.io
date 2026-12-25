"""Restore ReF's dictionary numbers after the first-letter test.

    python tools/whose-word.py sources/corpora
"""
from collections import Counter, defaultdict
import csv
import importlib
import random
import unicodedata

book = importlib.import_module("book-initial")
initials = book.initials


def read():
    counts = defaultdict(Counter)
    ids = defaultdict(set)
    for p in sorted(p for d in ("ref-mlu", "ref-rub") for p in (initials.SOURCE / d).glob("*.xml")):
        for head, body in initials.RECORD.findall(p.read_text(encoding="utf8")):
            m = initials.FORM.search(head)
            if not m:
                continue
            w = unicodedata.normalize("NFC", m[1].lower().replace("ſ", "s"))
            if len(w) < 4 or not w.isalpha() or w[0] not in "pbt":
                continue
            counts[w[1:], w[1:]][p.stem, w[0]] += 1
            entry = initials.ENTRY.search(body)
            if entry:
                ids[w].add(entry[1])
    return counts, ids


def group(ids, a, b):
    if not ids[a] or not ids[b]:
        return "Missing number"
    if ids[a] & ids[b]:
        return "Shared entry"
    return "Separate entries"


def main():
    counts, ids = read()
    out = []
    for ab in ("pb", "pt"):
        a, b = ab
        pairs = list(book.families(counts, a, b))
        assert len(pairs) == {"pb": 1232, "pt": 272}[ab]
        assert round(book.guess(pairs)[-1], 3) == {"pb": 78.080, "pt": 72.629}[ab]
        for label in ["Shared entry", "Separate entries", "Missing number"]:
            subset = [(tail, votes) for tail, votes in pairs if group(ids, a+tail, b+tail) == label]
            examples = sorted(subset, key=lambda item: (-len(item[1]), item[0]))
            example = next((tail for tail, _ in examples if len(ids[a+tail]) == len(ids[b+tail]) == 1),
                           examples[0][0] if examples else None)
            words = "None"
            if example:
                words = " / ".join(c+example+" ("+(", ".join(sorted(ids[c+example])) or "?")+")"
                                   for c in ab)
            rng = random.Random(ab+label)
            scores = book.guess(subset)
            score = scores.pop()
            trials = [book.guess(subset, rng)[-1] for _ in range(100)] if score is not None else []
            values = [score, min(trials), max(trials)] if trials else [None]*3
            out.append([a+"/"+b, label, len(subset), *scores, *[
                f"{v:.3f}" if v is not None else "Too few examples" for v in values], words])
            print(*out[-1], flush=True)
    with (initials.ROOT / "meaning/whose-word.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("pair label groups files first first_hits second second_hits right low high example".split())
        writer.writerows(out)


if __name__ == "__main__":
    main()
