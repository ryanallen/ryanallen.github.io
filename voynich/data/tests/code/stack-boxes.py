"""Where do matching strings start in the existing page measurements?

    python tools/stack-boxes.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
from itertools import combinations
import mmap
import re
import statistics
import numpy as np

edge = importlib.import_module("stack-edges")
grid = edge.grid


def boxes(meta):
    permitted = {r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    if not set(meta) <= permitted:
        raise ValueError("Working pages only")
    rows = defaultdict(dict)
    pattern = rb"(?m)^(?:"+b"|".join(re.escape(k.encode()) for k in sorted(meta))+rb")\t[^\r\n]*"
    with (grid.ROOT/"glyphs/boxes.tsv").open("rb") as f:
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as src:
            for m in re.finditer(pattern, src):
                key, locus, n, word, theirs, x0, y0, x1, y1, match, fit = m[0].decode().split("\t")
                if word != theirs or match != "1.00" or not fit[:1].isdigit() or "?" in word:
                    continue
                if int(x0)<int(x1) and int(y0)<int(y1):
                    rows[key][locus, int(n)] = (word, int(x0), int(x1), (int(y0)+int(y1))/2)
    return rows


def spots(lines, boxes):
    locs, widths = [], []
    for i, line in enumerate(lines):
        words = grid.words_of(line["body"], False)
        signs = [edge.signs({"body":w}) for w in words]
        flat = sum(signs[:-1], ())
        x = 0
        for j, (w, letters) in enumerate(zip(words, signs)):
            box = boxes.get((line["locus"], j+1))
            if box and box[0]==w and j and j<len(words)-1 and letters:
                _, left, right, y = box
                widths.append((right-left)/len(letters))
                run = flat[x:x+6]
                if len(run)==6 and "?" not in run:
                    locs.append((run, i, x, left, y, len(letters)))
            x += len(letters)
    return locs, statistics.median(widths) if widths else 0


def count(locs, width, rng, trials=500):
    groups, pool = defaultdict(list), defaultdict(list)
    for i, (run, line, pos, x, y, size) in enumerate(locs):
        groups[run].append(i)
        pool[size].append(i)
    pairs = [[], []]
    for group in groups.values():
        for i, j in combinations(group, 2):
            d = locs[j][1]-locs[i][1]
            if 1<=d<=5 and locs[i][4]<locs[j][4]:
                pairs[int(d>1)].append((i,j))
    x = np.array([r[3] for r in locs])
    pos = np.array([r[2] for r in locs])
    shuffled = np.tile(x, (trials, 1))
    for g in pool.values():
        if len(g)>1:
            shuffled[:, g] = rng.permuted(shuffled[:, g], axis=1)
    for group in pairs:
        if not group:
            yield np.zeros(5+trials, dtype=int)
            continue
        i,j = np.array(group).T
        by_place = abs(pos[i]-pos[j])<=1
        by_box = abs(x[i]-x[j])<=width
        same = (by_place & by_box).sum()
        mixed = (abs(shuffled[:,i]-shuffled[:,j])<=width).sum(axis=1)
        yield np.r_[1, len(group), by_place.sum(), by_box.sum(), same, mixed]


def main():
    rng = np.random.default_rng(179)
    check = [(tuple("rabbit"),0,2,50,10,6),(tuple("rabbit"),1,2,90,30,6),
             (tuple("rabbit"),3,8,51,60,6)]
    a,b = count(check, 5, rng)
    assert list(a[:5])==[1,1,1,0,0] and list(b[:5])==[1,2,0,1,0]
    meta = {r["page"]:r for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"
            and r["currier"] in ("A","B")}
    coords = boxes(meta)
    pages = defaultdict(list)
    for row in grid.read_voynich():
        if row["page"] in meta and row["unit"]=="P" and not row["sequence"] and edge.signs(row):
            pages[row["page"]].append(row)
    out = []
    for style in "AB":
        total = np.zeros((2,505),dtype=int)
        n = 0
        for k in sorted(pages):
            if meta[k]["currier"] != style or len(pages[k])<2:
                continue
            locs, width = spots(pages[k], coords[k])
            n += len(locs)
            total += np.array(list(count(locs, width, rng)))
        for name, row in zip(("Next line", "Two to five lines down"), total):
            vals = row[5:]
            out.append([style, name, n, *row[:5], f"{vals.mean():.3f}", min(vals), max(vals),
                        sum(vals>=row[3])])
            print(*out[-1])
    with (grid.ROOT/"meaning/stack-boxes.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("style distance places pages pairs typed measured both mean low high matches".split())
        writer.writerows(out)


if __name__ == "__main__":
    main()
