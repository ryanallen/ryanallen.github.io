"""The shape of the Voynich's starred paragraphs set against the shape of period herbals and recipe books: how many
entries, how long each is, how each opens, and whether a stretch of paragraph lengths follows a stretch of entry
lengths in order.

The books on disk: the LVII Ricette (a Tuscan recipe book), the Alchemical Herbal (Latin prose, 98 herbs) and Macer's
De viribus herbarum (Latin verse), each cut into its entries (formula.py reads the two herbals). The Voynich: the
paragraphs of the development pages of the stars section (section S), in page order, from grid.py's lines.

The alignment: for every window of 20 consecutive paragraphs and every window of 20 consecutive entries, the
correlation of their log lengths; the best over all pairs, against the paragraphs shuffled 500 times.

    python -I voynich/tools/recipes.py            write anchors/recipe-books.tsv, recipe-shape.tsv, recipe-align.tsv
    python -I voynich/tools/recipes.py --web      web/site/data/recipes.json
    python -I voynich/tools/recipes.py --check
    python -I voynich/tools/recipes.py --self-test
"""

import argparse
import collections
import csv
import importlib.util
import json
import math
import pathlib
import random
import re
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
BOOKS = ROOT / "anchors" / "recipe-books.tsv"
SHAPE = ROOT / "anchors" / "recipe-shape.tsv"
ALIGN = ROOT / "anchors" / "recipe-align.tsv"
WEB = ROOT / "web" / "site" / "data" / "recipes.json"
SEED = 20261117
SHUFFLES = 500
WIN = 20


def tool(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def book_entries():
    """{book: [entry: [words]]}"""
    import grid
    fm = tool("formula")
    out = {"macer": [[w for l in e["lines"] for w in l] for e in fm.macer_entries()],
           "alchemical-herbal": [[w for l in e["lines"] for w in l] for e in fm.alchemical_entries()]}
    rec = collections.OrderedDict()
    for l in grid.read_ricette((ROOT / "sources" / "controls" / "ricette-raw.txt").read_text(encoding="utf-8")):
        rec.setdefault(l["locus"], []).extend(grid.words_of(l["body"], True))
    out["ricette"] = [ws for ws in rec.values() if ws]
    return out


def star_paragraphs():
    """[(page, first locus, [words])] for the development pages of the stars section, in page order."""
    import grid
    paras = []
    for l in grid.read_voynich():
        if l["section"] != "S" or l["unit"] != "P" or l.get("sequence"):
            continue
        ws = grid.words_of(l["body"], False)
        if l["start"] or not paras or paras[-1][0] != l["page"]:
            paras.append((l["page"], l["locus"], []))
        paras[-1][2].extend(ws)
    return [p for p in paras if p[2]]


def shape(entries):
    lens = [len(e) for e in entries]
    first = collections.Counter(e[0] for e in entries if e)
    top, n = first.most_common(1)[0] if first else ("", 0)
    return {"entries": len(entries), "median_words": statistics.median(lens), "mean_words": round(statistics.mean(lens), 1),
            "cv": round(statistics.pstdev(lens) / statistics.mean(lens), 3),
            "top_opening": top, "top_opening_share": round(n / len(entries), 3),
            "distinct_openings_share": round(len(first) / len(entries), 3)}


def corr(a, b):
    ma, mb = statistics.mean(a), statistics.mean(b)
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if not va or not vb:
        return 0.0
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def best_window(v, b, win=WIN):
    lv, lb = [math.log(x) for x in v], [math.log(x) for x in b]
    best = (-2.0, 0, 0)
    for i in range(len(lv) - win + 1):
        for j in range(len(lb) - win + 1):
            c = corr(lv[i:i + win], lb[j:j + win])
            if c > best[0]:
                best = (c, i, j)
    return best


def align(v, b, shuffles=SHUFFLES, seed=SEED, win=WIN):
    real = best_window(v, b, win)
    rng = random.Random(seed)
    s = list(v)
    ge = 0
    tot = 0.0
    for _ in range(shuffles):
        rng.shuffle(s)
        c = best_window(s, b, win)[0]
        tot += c
        ge += c >= real[0]
    return real, tot / shuffles, (ge + 1) / (shuffles + 1)


def build():
    books = book_entries()
    paras = star_paragraphs()
    vlen = [len(p[2]) for p in paras]
    brow = []
    for name, entries in books.items():
        brow.append({"text": name, **shape(entries)})
    brow.append({"text": "voynich stars section (development pages)", **shape([p[2] for p in paras])})
    arow = []
    for name, entries in books.items():
        (c, i, j), mean, p = align(vlen, [len(e) for e in entries if e])
        arow.append({"book": name, "window": WIN, "best_correlation": round(c, 3), "voynich_from": paras[i][1],
                     "book_from_entry": j + 1, "shuffled_mean_best": round(mean, 3), "p": round(p, 4)})
    return brow, paras, arow


def write(brow, paras, arow):
    def w(path, head, rows, cols):
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(head + "\n" + "\t".join(cols) + "\n")
            for r in rows:
                f.write("\t".join(str(r[c]) for c in cols) + "\n")
    w(BOOKS, "# written by tools/recipes.py: each text's entries (paragraphs for the Voynich), their length in words, how varied, and how they open",
      brow, ["text", "entries", "median_words", "mean_words", "cv", "top_opening", "top_opening_share", "distinct_openings_share"])
    w(SHAPE, "# written by tools/recipes.py: the stars section's paragraphs on the development pages, in page order",
      [{"n": k, "page": p, "locus": loc, "words": len(ws), "first": ws[0]} for k, (p, loc, ws) in enumerate(paras, 1)],
      ["n", "page", "locus", "words", "first"])
    w(ALIGN, f"# written by tools/recipes.py, seed {SEED}: the best correlation of log lengths between {WIN} consecutive paragraphs and {WIN} consecutive entries, against {SHUFFLES} shuffles of the paragraphs",
      arow, ["book", "window", "best_correlation", "voynich_from", "book_from_entry", "shuffled_mean_best", "p"])


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))


def web_data():
    return {"books": read(BOOKS), "align": read(ALIGN), "paragraphs": len(read(SHAPE))}


def check():
    for f in (BOOKS, SHAPE, ALIGN):
        if not f.exists():
            return [f"{f.name} missing"]
    faults = []
    if len(read(SHAPE)) < 100:
        faults.append("fewer than 100 starred paragraphs")
    if WEB.exists() and json.loads(WEB.read_text(encoding="utf-8")) != web_data():
        faults.append("web/site/data/recipes.json is out of date: run --web")
    return faults


def self_test():
    fails = 0

    def expect(name, ok):
        nonlocal fails
        if not ok:
            fails += 1
            print("FAIL", name)

    rng = random.Random(7)
    book = [rng.randint(15, 160) for _ in range(80)]
    # a made-up script keeps a book's entries' lengths (scaled, with a little noise): a stretch of it among other paragraphs
    v = [rng.randint(15, 160) for _ in range(30)] + [max(3, int(x * 0.7 + rng.randint(-3, 3))) for x in book[20:60]] + [rng.randint(15, 160) for _ in range(30)]
    (c, i, j), mean, p = align(v, book, shuffles=100)
    expect("a book written in a made-up script is found where it stands", c > 0.95 and p < 0.02 and abs(i - 30 - (j - 20)) <= 2)
    s = list(v)
    rng.shuffle(s)
    expect("none on a shuffled copy", align(s, book, shuffles=100)[2] > 0.02)
    sh = shape([["take", "x"], ["take", "y", "z"], ["name"]])
    expect("a shape counts entries, lengths and openings", sh["entries"] == 3 and sh["top_opening"] == "take" and sh["top_opening_share"] == round(2 / 3, 3))
    print(f"self-test: {fails} failures")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--web", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.check:
        faults = check()
        for f in faults:
            print(f)
        print(f"check: {len(faults)} faults")
        return 1 if faults else 0
    if a.web:
        WEB.write_text(json.dumps(web_data(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("wrote", WEB)
        return 0
    brow, paras, arow = build()
    write(brow, paras, arow)
    for r in brow + arow:
        print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
