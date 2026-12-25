"""Guess a word's first letter without looking up its dictionary entry.

    python tools/blind-initial.py sources/corpora
"""
from collections import defaultdict, Counter
import csv
import importlib
import unicodedata
import numpy as np

book = importlib.import_module("book-initial")
initials = book.initials


def read():
    files = {}
    for path in sorted(p for d in ("ref-mlu", "ref-rub") for p in (initials.SOURCE / d).glob("*.xml")):
        words = []
        for head, _ in initials.RECORD.findall(path.read_text(encoding="utf8")):
            m = initials.FORM.search(head)
            if m:
                w = unicodedata.normalize("NFC", m[1].lower().replace("ſ", "s"))
                if len(w) >= 4 and w.isalpha() and w[0] in "pbt":
                    words.append(w)
        assert path.stem not in files
        files[path.stem] = words
    return files


def test(files, a, b, tries=100):
    tails, positions, bins = {}, {}, defaultdict(list)
    for doc, words in enumerate(files.values()):
        for w in words:
            if w[0] in (a, b):
                tail = tails.setdefault(w[1:], len(tails))
                pos = positions.setdefault((doc, tail), len(positions))
                bins[doc, len(w)].append((pos, 1 if w[0] == a else -1))
    docs, rest = np.array(list(positions)).T
    pos, original = np.array([item for group in bins.values() for item in group]).T
    limits = np.cumsum([0]+[len(group) for group in bins.values()])
    spans = [(i, j) for i, j in zip(limits, limits[1:]) if np.ptp(original[i:j])]
    rng = np.random.default_rng(163)
    for t in range(tries+1):
        signs = original.copy()
        if t:
            for i, j in spans:
                rng.shuffle(signs[i:j])
        votes = np.sign(np.bincount(pos, signs))
        qualifies = (np.bincount(rest, votes > 0)>0) & (np.bincount(rest, votes < 0)>0)
        selected = (votes != 0) & qualifies[rest]
        keep = selected & (np.bincount(docs, selected)[docs] >= 2)
        total = np.bincount(docs, votes*selected)
        pts = .5*(1+np.sign(total[docs]-votes)*votes)
        x, y = pts[keep & (votes>0)], pts[keep & (votes<0)]
        file_count = len(set(docs[keep]))
        if t <= 1:
            counts = defaultdict(Counter)
            for ix, sign in zip(pos, signs):
                tail = rest[ix]
                counts[tail, tail][docs[ix], a if sign == 1 else b] += 1
            check = list(book.families(counts, a, b))
            assert len(check) == qualifies.sum()
            assert book.guess(check)[:5] == [file_count, len(x), x.sum(), len(y), y.sum()]
        rate = 50*(x.mean()+y.mean()) if len(x)*len(y) else None
        yield [a+"/"+b, qualifies.sum(), t, file_count, len(x), x.sum(), len(y), y.sum(),
               f"{rate:.3f}" if rate is not None else "Too few examples"]


def main():
    files = read()
    out = []
    for letters in ("pb", "pt"):
        block = list(test(files, *letters))
        print(*block[0], flush=True)
        for i in (1, 3, 8):
            values = [float(r[i]) for r in block[1:]]
            print(i, min(values), np.mean(values), max(values), flush=True)
        out.extend(block)
    with (initials.ROOT / "meaning/blind-initial.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("pair groups trial files first first_hits second second_hits right".split())
        writer.writerows(out)


if __name__ == "__main__":
    main()
