"""Look for food names in consecutive recipes and in a heading and its instructions."""
import csv
import importlib
import random
import re

nim = importlib.import_module("note-so-nim")
FOODS = {
    "nuts": r"n[uü][sz]+(?:e|en|kern|kernn|kernen)?",
    "fish": r"[vf][iy]sch(?:e|en+)?",
    "milk": r"m[iy]l[iy]?(?:ch|h)",
    "vinegar": r"e[sz]+[iy](?:ch|g|ck)",
    "meat": r"[vf]l(?:ei|ai|ey|ay)sch",
    "eggs": r"(?:ei|ey|ai|ay)(?:er|r)",
    "cheese": r"[ck]a[sz]+(?:e|en)?",
    "butter": r"(?:p|b)ut+er",
    "sugar": r"(?:cz|z)u[cgk]+er",
    "apples": r"apf?el(?:n)?",
    "pears": r"[bp]irn(?:e|en)?",
    "wine": r"w(?:ei|ai|ey|ay|i|y)n",
    "honey": r"hon[iy](?:g|ch)",
    "bread": r"[bp]ro[td]",
    "salt": r"sal[tz]+",
    "almonds": r"mandel(?:n|nn)?",
}
FOOD = re.compile("|".join(f"(?P<{name}>{pattern})" for name, pattern in FOODS.items()))


def ingredients(words):
    return {m.lastgroup for w in words if (m := FOOD.fullmatch(w))}


def consecutive(items):
    hits = [(a, b) for a, b in zip(items, items[1:]) if "nuts" in a and "fish" in b]
    return len(hits), sum("milk" in a and "vinegar" in b for a, b in hits)


def score(heads, bodies):
    hits = compared = 0
    for i, h in enumerate(heads):
        if not h:
            continue
        own = len(h & bodies[i])
        for j, b in enumerate(bodies):
            if i == j:
                continue
            other = len(h & b)
            hits += (own > other) + .5*(own == other)
            compared += 1
    return hits, compared


def main():
    assert ingredients("nuss visch milch essig".split()) == {"nuts", "fish", "milk", "vinegar"}
    assert score([{"fish"}, set()], [{"fish"}, set()]) == (1, 1)
    assert score([{"fish"}, set()], [set(), set()]) == (.5, 1)
    rng = random.Random(144)
    trials = [[0, 0, 0, 0] for _ in range(100)]
    actual = [0, 0, 0]
    comparisons = headings = files = 0
    for path in sorted((nim.ROOT / "sources/corpora/corema").rglob("*.xml")):
        items, heads, bodies = [], [], []
        root = nim.ET.parse(path)
        for n, seg in enumerate(root.findall(".//{*}body/{*}ab/{*}seg"), 1):
            words = nim.words(seg)
            items.append(ingredients(words))
            if len(items) > 1 and consecutive(items[-2:])[1]:
                print("Check", path.name, n-1, n)
            lead = nim.opening(words)
            if not lead:
                continue
            _, so, i = lead
            for h in seg.iter():
                if h.get("type") not in {"heading", "heding", "headin"} and h.get("style") != "heading":
                    continue
                title = nim.words(h)
                if title and words[:len(title)] == title and len(title) <= i-int(so):
                    heads.append(ingredients(title) - {"vinegar"})
                    bodies.append(ingredients(words[i+1:]) - {"vinegar"})
                    break
        a, b = consecutive(items)
        actual[0] += a
        actual[1] += b
        if len(heads) > 1 and any(heads):
            headings += sum(map(bool, heads))
            files += 1
            points, count = score(heads, bodies)
            actual[2] += points
            comparisons += count
        for trial in trials:
            rng.shuffle(items)
            a, b = consecutive(items)
            trial[0] += a
            trial[1] += b
            if len(heads) < 2 or not any(heads):
                continue
            rng.shuffle(bodies)
            trial[2] += score(heads, bodies)[0]
            fake = [b | {rng.choice(sorted(h))} if h else b for h, b in zip(heads, bodies)]
            trial[3] += score(heads, fake)[0]
    print(files, headings, comparisons)
    pct = lambda x: f"{100*x/comparisons:.2f}"
    rows = [["Book order", actual[0], actual[1], pct(actual[2]), ""]]
    rows += [[str(i+1), a, b, pct(x), pct(y)] for i, (a, b, x, y) in enumerate(trials)]
    print(rows[0])
    for col in zip(*trials):
        print(min(col), max(col), pct(min(col)), pct(max(col)))
    with (nim.ROOT / "meaning/note-foods.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("trial nutfish both score fake".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
