"""Passages that recur nearly the same on different pages, aligned sign by sign to find which signs stand for one another.

Windows of four consecutive words in a paragraph line, on the development pages. Two windows on different pages are a
near repeat when they share at least two words in the same places and their signs (EVA, one character a sign) are at
most one edit in five apart, and not identical. Their count is set against the same search on the text with its words
shuffled within each hand and section (grid.py's shuffled()), 20 times. Each pair is aligned sign by sign and the
signs that stand opposite each other are counted, then set against the sign grid's columns and rows (grid/grid.tsv).

    python -I voynich/tools/near-repeats.py            write grid/near-repeats.tsv and grid/near-repeat-swaps.tsv
    python -I voynich/tools/near-repeats.py --web      web/site/data/near-repeats.json, for grid.html
    python -I voynich/tools/near-repeats.py --check
    python -I voynich/tools/near-repeats.py --self-test
"""

import argparse
import collections
import csv
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "grid" / "near-repeats.tsv"
SWAPS = ROOT / "grid" / "near-repeat-swaps.tsv"
WEB = ROOT / "web" / "site" / "data" / "near-repeats.json"
SEED = 20261117
K = 4
SHUFFLES = 20


def align(a, b):
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
    out, i, j = [], n, m
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            out.append((a[i - 1], b[j - 1]))
            i, j = i - 1, j - 1
        elif i and d[i][j] == d[i - 1][j] + 1:
            out.append((a[i - 1], "-"))
            i -= 1
        else:
            out.append(("-", b[j - 1]))
            j -= 1
    return d[n][m], out[::-1]


def windows(lines, k=K):
    """[(page, locus, i, (words))] for every k-word window of each line."""
    out = []
    for page, loc, ws in lines:
        for i in range(len(ws) - k + 1):
            out.append((page, loc, i, tuple(ws[i:i + k])))
    return out


def find(lines, k=K, limit=0.2):
    wins = windows(lines, k)
    index = collections.defaultdict(list)
    for n, (_, _, _, ws) in enumerate(wins):
        for p, w in enumerate(ws):
            index[(p, w)].append(n)
    shared = collections.Counter()
    for (p, w), ns in index.items():
        if len(ns) > 60:  # a very common word in one place joins too many windows to be a sign of a repeat
            continue
        for x in range(len(ns)):
            for y in range(x + 1, len(ns)):
                shared[(ns[x], ns[y])] += 1
    pairs = []
    for (x, y), s in shared.items():
        if s < 2:
            continue
        a, b = wins[x], wins[y]
        if a[0] == b[0] or a[3] == b[3]:
            continue
        sa, sb = ".".join(a[3]), ".".join(b[3])
        d, al = align(sa, sb)
        if d / max(len(sa), len(sb)) <= limit:
            pairs.append((a, b, d, al))
    # one pair per two loci: the nearest
    best = {}
    for a, b, d, al in pairs:
        key = (a[1], b[1])
        if key not in best or d < best[key][2]:
            best[key] = (a, b, d, al)
    return list(best.values())


def dev_lines():
    import grid
    out, meta = [], []
    for l in grid.read_voynich():
        if l["unit"] != "P" or l.get("sequence"):
            continue
        ws = grid.words_of(l["body"], False)
        out.append((l["page"], l["locus"], ws))
        meta.append(l)
    return out, meta


def shuffled_lines(meta, rng):
    import grid
    lw = grid.line_words(meta, "eva", False)
    sh = grid.shuffled(lw, rng)
    return [(l["page"], l["locus"], ["".join(w) for w in ws]) for l, ws in sh]


def grid_cells():
    col, row = {}, {}
    with open(ROOT / "grid" / "grid.tsv", encoding="utf-8") as f:
        for r in csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"):
            if r["alphabet"] == "eva":
                col[r["sign"]], row[r["sign"]] = r["column"], r["row"]
    return col, row


def build():
    lines, meta = dev_lines()
    pairs = find(lines)
    rng = random.Random(SEED)
    null = [len(find(shuffled_lines(meta, rng))) for _ in range(SHUFFLES)]
    swaps = collections.Counter()
    for a, b, d, al in pairs:
        for x, y in al:
            if x != y and x != "." and y != ".":
                swaps[tuple(sorted((x, y)))] += 1
    col, row = grid_cells()
    swap_rows = []
    for (x, y), n in swaps.most_common():
        where = "same column" if col.get(x) and col.get(x) == col.get(y) else ("same row" if row.get(x) and row.get(x) == row.get(y) else ("a gap" if "-" in (x, y) else "neither"))
        swap_rows.append({"a": x, "b": y, "count": n, "grid": where})
    A, B = [], []
    for r in swap_rows:
        if "-" not in (r["a"], r["b"]):
            A += [r["a"]] * r["count"]
            B += [r["b"]] * r["count"]
    ing = lambda a, b: a != b and ((col.get(a) and col.get(a) == col.get(b)) or (row.get(a) and row.get(a) == row.get(b)))
    real_g = sum(1 for a, b in zip(A, B) if ing(a, b))
    nul = []
    for _ in range(5000):
        bb = B[:]
        rng.shuffle(bb)
        nul.append(sum(1 for a, b in zip(A, bb) if ing(a, b)))
    summary = {"pairs": len(pairs), "shuffled_mean": round(sum(null) / len(null), 1), "shuffled_max": max(null),
               "p": round(sum(1 for v in null if v >= len(pairs)) / len(null), 3),
               "swaps": sum(swaps.values()),
               "substitutions": len(A), "substitutions_in_grid": real_g,
               "in_grid_chance": round(sum(nul) / len(nul), 1), "in_grid_p": round(sum(1 for v in nul if v >= real_g) / len(nul), 4)}
    return pairs, swap_rows, summary


def write(pairs, swap_rows, summary):
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        f.write(f"# written by tools/near-repeats.py, seed {SEED}: four-word windows on different development pages sharing two words in place and at most one sign edit in five apart; against the words shuffled within hand and section {SHUFFLES} times; substitutions in one grid column or row against the swaps' signs paired at random 5,000 times: {json.dumps(summary)}\n")
        f.write("locus_a\tpage_a\twords_a\tlocus_b\tpage_b\twords_b\tedits\talignment\n")
        for a, b, d, al in sorted(pairs, key=lambda p: p[2]):
            ali = " ".join(x if x == y else f"{x}/{y}" for x, y in al)
            f.write(f"{a[1]}\t{a[0]}\t{'.'.join(a[3])}\t{b[1]}\t{b[0]}\t{'.'.join(b[3])}\t{d}\t{ali}\n")
    with open(SWAPS, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/near-repeats.py: the signs that stand opposite each other in the near repeats' alignments, - a sign one copy lacks; grid: whether the two share a column or a row of grid/grid.tsv\n")
        f.write("a\tb\tcount\tgrid\n")
        for r in swap_rows:
            f.write(f"{r['a']}\t{r['b']}\t{r['count']}\t{r['grid']}\n")


def read(path):
    with open(path, encoding="utf-8") as f:
        head = f.readline()
        return list(csv.DictReader(f, delimiter="\t")), head


def web_data():
    pairs, head = read(OUT)
    swaps, _ = read(SWAPS)
    summary = json.loads(head[head.rindex(": {") + 2:])
    return {"summary": summary, "pairs": pairs[:60], "swaps": swaps[:20]}


def check():
    if not OUT.exists() or not SWAPS.exists():
        return ["grid/near-repeats.tsv or near-repeat-swaps.tsv missing"]
    faults = []
    pairs, _ = read(OUT)
    if any(p["page_a"] == p["page_b"] for p in pairs):
        faults.append("a pair on one page")
    if WEB.exists() and json.loads(WEB.read_text(encoding="utf-8")) != web_data():
        faults.append("web/site/data/near-repeats.json is out of date: run --web")
    return faults


def self_test():
    fails = 0

    def expect(name, ok):
        nonlocal fails
        if not ok:
            fails += 1
            print("FAIL", name)

    rng = random.Random(3)
    vocab = ["".join(rng.choice("abcdefgh") for _ in range(rng.randint(3, 6))) for _ in range(800)]
    lines = [(f"p{i}", f"p{i}.{j}", [rng.choice(vocab) for _ in range(8)]) for i in range(30) for j in range(6)]
    copy = list(lines[0][2][:4])
    # the copy with three sign swaps, on another page
    w = list(copy[1])
    w[0] = "x"
    copy[1] = "".join(w)
    w = list(copy[3])
    w[-1] = "y"
    w[1] = "z"
    copy[3] = "".join(w)
    lines[100] = (lines[100][0], lines[100][1], copy + lines[100][2][4:])
    found = find(lines)
    ok = [p for p in found if {p[0][1], p[1][1]} == {lines[0][1], lines[100][1]}]
    expect("a passage copied with three sign swaps is found", len(ok) == 1)
    if ok:
        sw = [(x, y) for x, y in ok[0][3] if x != y]
        expect("and its three swaps", len(sw) == 3)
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
    pairs, swap_rows, summary = build()
    write(pairs, swap_rows, summary)
    print(json.dumps(summary))
    for r in swap_rows[:12]:
        print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
