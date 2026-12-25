"""Can an ingredient absent from a recipe heading help identify the instructions?"""
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from fractions import Fraction
import importlib
import random
from statistics import mean

food = importlib.import_module("note-foods")
nim = food.nim


@dataclass
class Recipe:
    book: str
    number: int
    title: list
    body: list
    line: list

    def __post_init__(self):
        self.head = food.ingredients(self.title)
        self.foods = food.ingredients(self.body)
        self.runs = set(zip(*(self.body[i:] for i in range(5))))


def recipes():
    for path in sorted((nim.ROOT / "sources/corpora/corema").rglob("*.xml")):
        root = nim.ET.parse(path)
        for n, seg in enumerate(root.findall(".//{*}body/{*}ab/{*}seg"), 1):
            w = nim.words(seg)
            lead = nim.opening(w)
            if not lead:
                continue
            _, so, i = lead
            for h in seg.iter():
                if h.get("type") not in {"heading", "heding", "headin"} and h.get("style") != "heading":
                    continue
                title = nim.words(h)
                if title and w[:len(title)] == title and len(title) <= i-int(so):
                    break
            else:
                continue
            # Keep only lines bounded by two explicit breaks inside the entry.
            for el in seg.iter():
                if el.tag.endswith("}lb"):
                    marker = " splitword " if el.get("break") == "no" else " linebreak "
                    el.tail = marker + (el.tail or "")
            lines = " ".join(nim.words(seg)).split("linebreak")
            line = []
            pos = 0
            for k, text in enumerate(lines[:-1]):
                part = text.split()
                if k and pos > i and part and "splitword" not in part and "splitword" not in lines[k+1]:
                    line = part
                    break
                pos += len(part)
            body = w[i+1:]
            if line and "splitword" not in " ".join(lines[:k]) and body:
                assert body[pos-i-1:pos-i-1+len(line)] == line
                yield Recipe(path.stem, n, title, body, line)


def group(book):
    for family in ({"ds1", "m11"}, {"bs1", "er2", "sb2"}):
        if book in family:
            return family
    return {book}


def weights(rows, head):
    # How much more common is each food when this heading names the one we know?
    counts, named, paired = Counter(), Counter(), Counter()
    for r in rows:
        counts.update(r.foods)
        named.update(r.head & head)
        paired.update((a, b) for a in r.head & head for b in r.foods - head)
    return {b: sum(Fraction(paired[a, b], named[a]) - Fraction(counts[b], len(rows))
                   for a in head if named[a]) for b in counts.keys() - head}


def compare(w, left, right):
    score = lambda foods: sum(w.get(b, 0) for b in sorted(foods))
    a, b = score(left), score(right)
    return 1 if a > b else 0 if a < b else .5


def pairs(rows):
    books = defaultdict(list)
    for r in rows:
        books[r.book].append(r)
    for book, items in books.items():
        runs = set().union(*(r.runs for r in items))
        train = [r for r in rows if r.book not in group(book) and not r.runs & runs]
        pool = [word for r in items for word in r.body]
        for r in items:
            if not r.head:
                continue
            options = [s for s in items if s != r and
                       4*max(len(s.body), len(r.body)) <= 5*min(len(s.body), len(r.body))]
            if options:
                s = min(options, key=lambda x: (abs(len(x.body)-len(r.body)), x.number))
                yield r, s, weights(train, r.head), pool


def main():
    rng = random.Random(145)
    rows = list(recipes())
    assert group("ds1") == group("m11")
    assert compare({"eggs": 1}, {"fish"}, {"cheese"}) == .5
    assert compare({"eggs": 1}, {"eggs"}, set()) == 1
    assert compare({"eggs": -1}, {"eggs"}, set()) == 0
    details = []
    trials = [[0.0]*3 for _ in range(100)]
    for r, s, w, pool in pairs(rows):
        assert not w.keys() & r.head
        real = compare(w, r.foods, s.foods)
        labels = lambda items: ", ".join(sorted(items)) or "None"
        details.append([r.book.upper(), r.number, s.number, labels(r.head),
                        labels(r.foods-r.head), labels(s.foods-r.head), real])
        for trial in trials:
            fake = []
            for x in (r, s):
                mix = rng.choices(pool, k=len(x.body))
                copy = rng.choice([t for t in x.title if food.ingredients([t])]) if x.head else None
                fake.append([food.ingredients(mix),
                             food.ingredients([copy] + mix[1:] if copy else mix),
                             food.ingredients(x.line + mix[len(x.line):])])
            for t, (left, right) in enumerate(zip(*fake)):
                trial[t] += compare(w, left, right)
    scores = [[i, *row] for i, row in enumerate(trials, 1)]
    for name, cols, data in [("other-foods", "book own other heading first second points", details),
                             ("food-copies", "trial mix word line", scores)]:
        with (nim.ROOT / f"meaning/{name}.tsv").open("w", encoding="utf8", newline="") as out:
            writer = csv.writer(out, delimiter="\t", lineterminator="\n")
            writer.writerow(cols.split())
            writer.writerows(data)
    print(len(rows), len(details), Counter(d[0] for d in details), Counter(d[-1] for d in details))
    print(sum(d[-1] for d in details))
    for col in zip(*trials):
        print(min(col), mean(col), max(col))


if __name__ == "__main__":
    main()
