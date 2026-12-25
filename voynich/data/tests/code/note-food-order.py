"""Predict which of two foods appears first. Learn only from other recipe books."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import importlib
from itertools import combinations
import random

test = importlib.import_module("note-other-foods")


def order(words):
    return list(dict.fromkeys(m.lastgroup for w in words if (m := test.food.FOOD.fullmatch(w))))


def learn(train):
    frequency, position, pairs = Counter(), Counter(), Counter()
    for r in train:
        foods = order(r.body)
        frequency.update(foods)
        pairs.update(combinations(foods, 2))
        for i, token in enumerate(r.body):
            m = test.food.FOOD.fullmatch(token)
            if m and m.lastgroup in foods:
                position[m.lastgroup] += Fraction(i, len(r.body))
                foods.remove(m.lastgroup)
    return pairs, frequency, {a: -position[a]/frequency[a] for a in frequency}


def points(a, b):
    return 1 if a > b else 0 if a < b else .5


def main():
    assert order("visch vnd visch mit essig".split()) == ["fish", "vinegar"]
    rows = list(test.recipes())
    books = defaultdict(list)
    for r in rows:
        books[r.book].append(r)
    result = []
    rng = random.Random(147)
    for book, items in books.items():
        runs = set().union(*(r.runs for r in items))
        train = [r for r in rows if r.book not in test.group(book) and not r.runs & runs]
        pairs, freq, early = learn(train)
        for r in items:
            foods = order(r.body)
            if len(foods) < 2:
                continue
            a, b = foods[:2]
            # For a random list give each food one place, without repetitions.
            fake = foods.copy()
            rng.shuffle(fake)
            assert set(fake) == r.foods
            result.append([book.upper(), r.number, a, b, pairs[a, b], pairs[b, a],
                           points(pairs[a, b], pairs[b, a]), points(freq[a], freq[b]),
                           points(early[a], early[b]) if a in early and b in early else .5,
                           int(fake.index(a) < fake.index(b))])
    with (test.nim.ROOT / "meaning/food-order.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("book entry first next same reverse pair common early random".split())
        writer.writerows(result)
    for data in (result, [r for r in result if r[4]+r[5] >= 5]):
        print(len(data), len({r[0] for r in data}))
        for col in list(zip(*data))[6:]:
            print(sum(col), Counter(col))
    print(Counter((r[2], r[3]) for r in result).most_common(8))


if __name__ == "__main__":
    main()
