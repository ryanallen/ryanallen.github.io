"""Do two spellings share neighbors across different German files?

    python tools/across-books.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import numpy as np
import unicodedata

whose = importlib.import_module("whose-word")
initials = whose.initials


def read():
    books, counts, ids, index = [], defaultdict(lambda: defaultdict(int)), defaultdict(set), {}
    for p in sorted(p for d in ("ref-mlu", "ref-rub") for p in (initials.SOURCE / d).glob("*.xml")):
        words = []
        for head, body in initials.RECORD.findall(p.read_text(encoding="utf8")):
            m = initials.FORM.search(head)
            if not m:
                continue
            w = unicodedata.normalize("NFC", m[1].lower().replace("ſ", "s"))
            if not w.isalpha():
                continue
            words.append(index.setdefault(w, len(index)))
            if len(w) >= 4 and w[0] in "pb":
                counts[w[1:], w[1:]][p.stem, w[0]] += 1
                entry = initials.ENTRY.search(body)
                if entry:
                    ids[w].add(entry[1])
        books.append(np.array(words, dtype=np.int64))
    forms = [(tail, whose.group(ids, "p"+tail, "b"+tail))
             for tail, _ in whose.book.families(counts, "p", "b")]
    forms = [(tail, label == "Shared entry") for tail, label in forms if label != "Missing number"]
    assert len(forms) == 511
    lookup = np.full(len(index), -1, dtype=np.int64)
    for i, (tail, _) in enumerate(forms):
        for side, c in enumerate("pb"):
            lookup[index[c+tail]] = 2*i+side
    return books, lookup, np.array([s for _, s in forms])


def prepare(books, lookup):
    rows, labels, docs = [], [], []
    for doc, data in enumerate(books):
        targets = lookup[data]
        at = np.flatnonzero(targets >= 0)
        left, right = at[at > 0], at[at < len(data)-1]
        rows.append((data, np.concatenate([left-1, right+1])))
        labels.append(np.concatenate([2*targets[left], 2*targets[right]+1]))
        docs.append(np.full(len(left)+len(right), doc))
    return rows, np.concatenate(labels), np.concatenate(docs)


def cross(labels, docs, neighbor, size):
    # Count a left match with a left match, and a right with a right.
    key = ((labels//4)*2 + labels%2)*(neighbor.max()+1) + neighbor
    sign = labels//2%2

    def count(keys):
        _, ii = np.unique(keys, return_inverse=True)
        ab = np.bincount(2*ii+sign, minlength=2*(ii.max()+1)).reshape(-1, 2)
        return np.bincount(labels//4, (1-sign)*ab[ii, 1], minlength=size)

    return count(key)-count(key*(docs.max()+1)+docs)


def compare(score, labels, groups):
    a = b = n = 0
    for indices in groups:
        same = labels[indices]
        x = score[indices]
        w = min(same.sum(), (~same).sum())
        assert w
        n += w
        a += w*x[same].mean()
        b += w*x[~same].mean()
    return [100*v/n for v in (a, b, a-b)]


def main():
    z = np.array
    assert cross(z([0, 2, 2, 3]), z([0, 0, 1, 2]), z([4, 4, 4, 4]), 1)[0] == 1
    books, lookup, same = read()
    rows, codes, docs = prepare(books, lookup)
    base = cross(codes, docs, np.zeros_like(docs), len(same))
    bins = defaultdict(list)
    freq = np.bincount(np.concatenate([lookup[b][lookup[b]>=0] for b in books]), minlength=2*len(same))
    for i, (p, b) in enumerate(freq.reshape(-1, 2)):
        if base[i]:
            bins[int(p).bit_length(), int(b).bit_length()].append(i)
    groups = [np.array(v) for v in bins.values() if same[v].any() and not same[v].all()]
    a = int(same[np.concatenate(groups)].sum())
    b = sum(map(len, groups))-a
    data = []
    rng = np.random.default_rng(166)
    for kind in ("Original", "Dictionary labels", "Neighbors"):
        for t in range(1 if kind == "Original" else 100):
            truth = same.copy()
            if kind == "Dictionary labels":
                for g in groups:
                    truth[g] = rng.permutation(same[g])
                rates = original
            else:
                words = np.concatenate([(rng.permutation(raw) if kind == "Neighbors" else raw)[idx]
                                        for raw, idx in rows])
                rates = cross(codes, docs, words, len(same))/np.maximum(base, 1)
                if kind == "Original":
                    original = rates
            v = compare(rates, truth, groups)
            data.append([kind, 0 if kind == "Original" else t+1, a, b, *[f"{x:.6f}" for x in v]])
        scores = [float(r[-1]) for r in data if r[0] == kind]
        print(data[0], kind, min(scores), max(scores), sum(v>=float(data[0][-1]) for v in scores), flush=True)
    with (initials.ROOT / "meaning/across-books.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("kind trial same other left right diff".split())
        writer.writerows(data)


if __name__ == "__main__":
    main()
