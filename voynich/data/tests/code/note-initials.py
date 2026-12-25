"""Compare spellings of words filed under the same dictionary entry in ReF."""
from collections import defaultdict
import csv
from itertools import combinations
from pathlib import Path
import random
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources/corpora/ref/ReF-v1.0.2"
PAIRS = ["pb", "pt", "bt", "dt", "gk"]
ROUNDS = 100
RECORD = re.compile(r"<tok_anno\b([^>]*)>(.*?)</tok_anno>", re.S)
FORM = re.compile(r'\butf="([^"]+)"')
ENTRY = re.compile(r'<lemmaId tag="\[([A-Z0-9]+)\]"')


def read(path):
    forms = defaultdict(set)
    for head, body in RECORD.findall(path.read_text(encoding="utf8")):
        match = ENTRY.search(body)
        word = FORM.search(head)
        if not match or not word:
            continue
        w = unicodedata.normalize("NFC", word[1].lower().replace("ſ", "s"))
        if len(w) >= 4 and w.isalpha():
            forms[w].add(match[1])
    return forms


def count(forms, seed):
    lengths = defaultdict(list)
    families = defaultdict(list)
    for word in sorted(forms):
        lengths[len(word)].append(word)
        for entry in forms[word]:
            families[entry, word[1:]].append(word)
    possible = [(key[0], a, b) for key, words in families.items()
                for a, b in combinations(words, 2)]

    def score(initials):
        found = defaultdict(dict)
        for entry, a, b in possible:
            key = "".join(sorted((initials[a], initials[b])))
            if key[0] != key[1]:
                found[key][entry] = (a, b)
        return found

    initials = {w: w[0] for w in forms}
    real = score(initials)
    # A one-to-one renaming of every letter preserves every equality.
    alphabet = sorted(set("".join(forms)) | set("".join(PAIRS)))
    rename = dict(zip(alphabet, reversed(alphabet)))
    copy = score({w: rename[w[0]] for w in forms})
    shuffled = defaultdict(list)
    rng = random.Random(seed)
    for _ in range(ROUNDS):
        for words in lengths.values():
            letters = [w[0] for w in words]
            rng.shuffle(letters)
            initials.update(zip(words, letters))
        mixed = score(initials)
        for pair in PAIRS:
            shuffled[pair].append(len(mixed["".join(sorted(pair))]))
    for pair in PAIRS:
        seen = real["".join(sorted(pair))]
        copied = copy["".join(sorted(rename[c] for c in pair))]
        assert seen == copied
        yield pair, seen, len(copied), shuffled[pair]


def main():
    paths = sorted(p for d in ("ref-mlu", "ref-rub") for p in (SOURCE / d).glob("*.xml"))
    assert paths
    summary = defaultdict(list)
    details = []
    for path in paths:
        forms = read(path)
        if not forms:
            continue
        for pair, seen, copied, shuffles in count(forms, path.name):
            summary[pair].append((len(seen), copied, shuffles))
            for entry, (a, b) in sorted(seen.items()):
                details.append([path.stem, "/".join(pair), entry, a, b])
    rows = []
    for pair in PAIRS:
        hits, copies, trials = zip(*summary[pair])
        totals = list(map(sum, zip(*trials)))
        rows.append(["/".join(pair), len(hits), sum(bool(n) for n in hits),
                     sum(hits), min(totals), max(totals), sum(copies)])
        print(*rows[-1])
    for name, head, data in [
        ("note-initials", "pair files found hits low high copy", rows),
        ("note-initial-words", "file pair entry first second", details),
    ]:
        with (ROOT / "meaning" / (name + ".tsv")).open("w", encoding="utf8", newline="") as out:
            writer = csv.writer(out, delimiter="\t", lineterminator="\n")
            writer.writerow(head.split())
            writer.writerows(data)


if __name__ == "__main__":
    main()
