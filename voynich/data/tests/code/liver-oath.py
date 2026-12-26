"""Look for liver and 'then take' in the same entry in the Graz cookbooks."""
import csv
import importlib
import random
import re

source = importlib.import_module("note-so-nim")
liver = re.compile(r"\b[bp]o[ckhsx]+e?s? ?le[bv]er\w*")
exact = re.compile(r"\bpox ?leber\b")


def read():
    for path in sorted((source.ROOT/"sources/corpora/corema").rglob("*.xml")):
        body = source.ET.parse(path).find(".//{*}body")
        yield path.stem, [" ".join(source.words(g)) for g in body.findall("./{*}ab/{*}seg")]


def run(books, phrase, name):
    rng = random.Random(505)
    groups = []
    hits = total = 0
    for book, rows in books:
        takes = {i for i, w in enumerate(rows) if phrase.search(w)}
        total += len(takes)
        tags = {i for i, w in enumerate(rows) if liver.search(w)}
        if not tags:
            continue
        groups.append((len(rows), len(tags), takes))
        hits += len(tags & takes)
        for i in sorted(tags):
            w = rows[i]
            yield [name, book, i+1, liver.search(w)[0], int(bool(exact.search(w))),
                   int(i in takes), len(takes), len(rows), "-", "-"]
    tries = 10000
    matched = 0
    for _ in range(tries):
        count = sum(len(set(rng.sample(range(n), k)) & take) for n, k, take in groups)
        matched += count >= hits
    yield [name, "All", sum(k for _, k, _ in groups), "-",
           sum(bool(exact.search(w)) for _, rows in books for w in rows),
           hits, total, sum(len(rows) for _, rows in books), tries, matched]


if __name__ == "__main__":
    assert exact.search("pox leber") and not exact.search("poxpluot")
    assert liver.search("aines bockes leber") and not liver.search("hirs leber")
    books = list(read())
    print(len(books), "books")
    with (source.ROOT/"meaning/liver-oath.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("spelling book entry form exact both takes size tries matched".split())
        for phrase, name in [(re.compile(r"\bso nimm?\b"), "nim or nimm"),
                             (re.compile(r"\bso n[iy]m(?:m|e)?\b"), "Also y or final e")]:
            for row in run(books, phrase, name):
                wr.writerow(row)
                if row[1] == "All" or row[5]:
                    print(*row)
