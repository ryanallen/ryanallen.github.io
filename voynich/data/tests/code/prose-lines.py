"""Put passages of Franz Kafka's Der Prozess into the line lengths of the working star pages.

    python tools/prose-lines.py sources/corpora

Use the UTF-8 text at https://www.gutenberg.org/cache/epub/69327/pg69327.txt
as sources/latin-notes/work/prose/pg69327.txt.
"""
import csv
import importlib
import random
import re
import statistics

omit = importlib.import_module("omit-line")
order = omit.order


def paragraphs():
    path = order.grid.ROOT / "sources/latin-notes/work/prose/pg69327.txt"
    text = path.read_text(encoding="utf8")
    book = text[text.index("Jemand mußte Josef"):text.index("NACHWORT")]
    return [re.findall(r"[^\W\d_]+", p.lower()) for p in re.split(r"\n\s*\n", book) if not p.isupper()]


def fit(words, lengths):
    assert len(words) == sum(lengths)
    it = iter(words)
    return [[next(it) for _ in range(n)] for n in lengths]


def sample(original, pool, rng):
    chosen = sorted(rng.sample(range(len(original)), 120))
    by_size = sorted(chosen, key=lambda i: -sum(map(len, original[i][1])))
    pieces = {}
    left = list(pool)
    for i in by_size:
        pg, p = original[i]
        lengths = list(map(len, p))
        n = sum(lengths)
        eligible = [j for j, words in enumerate(left) if len(words) >= n]
        words = left.pop(rng.choice(eligible))
        start = rng.randrange(len(words)-n+1)
        pieces[i] = (pg, p, fit(words[:n], lengths), fit(words[-n:], lengths),
                     fit(words[start:start+n], lengths))
    groups = [[] for _ in range(4)]
    last = None
    for i in chosen:
        k, *variants = pieces[i]
        if last != k:
            for group in groups:
                group.append([])
            last = k
        for group, p in zip(groups, variants):
            group[-1].append(p)
    return groups


def main():
    pool = paragraphs()
    results = []
    for name, raw in order.star_texts():
        original = [(k, p) for k, page in enumerate(raw) for p in order.paragraphs(page) if len(p) >= 3]
        rng = random.Random(name)
        scores = []
        for t in range(1, 21):
            groups = sample(original, pool, rng)
            for label, pages in zip(("Original", "Kafka, start", "Kafka, end", "Kafka, random passage"), groups):
                for kind in ("Neither", "First", "Last"):
                    part = [[omit.cut(p, kind) for p in page] for page in pages]
                    n, _, points = order.scores(order.count(part))
                    results.append([name, t, label, kind, n, points, f"{100*points/n:.3f}"])
                    if kind == "First":
                        scores.append(100*points/n)
        print(name, [round(statistics.median(scores[i::4]), 2) for i in range(4)], flush=True)
    with (order.grid.ROOT / "meaning/prose-lines.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("text sample source omitted pairs points percent".split())
        writer.writerows(results)


if __name__ == "__main__":
    main()
