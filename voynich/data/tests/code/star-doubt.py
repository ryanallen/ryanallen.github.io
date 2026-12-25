"""Vary only the reading of uncertain word breaks on matched working pages.

    python tools/star-doubt.py sources/corpora
"""
import csv
from collections import Counter
import importlib
import mmap
import random
import re

swap = importlib.import_module("star-swap")
grid = swap.order.grid


def read_lines(key, meta, it):
    assert meta["set"] == "development" and meta["section"] == "S"
    text = (grid.TEXT / (key+".txt")).read_text(encoding="utf8")
    z = [(r["locus"], r["body"]) for r in grid.read_page(key, text, meta)
         if r["unit"] == "P" and not r["sequence"] and r["body"]]
    pattern = rb"(?m)^<(" + re.escape(key.encode()) + rb"\.[^,>\r\n]+),[^>\r\n]{0,2}P[^>\r\n]*>([^\r\n]*)"
    t = [(m[1].decode(), grid.clean(m[2].decode("utf8"))) for m in re.finditer(pattern, it)]
    assert [k for k, s in z] == [k for k, s in t]
    return z, t


def main():
    with (grid.ROOT / "meaning/star-spaces.tsv").open(encoding="utf8") as f:
        items = list(csv.DictReader(f, delimiter="\t"))
    meta = {r["page"]: r for r in grid.read_tsv(grid.HOLDOUT)}
    with (grid.ROOT / "sources/voynich-nu/data/IT2a-n.txt").open("rb") as source:
        with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as it:
            pages = {key: read_lines(key, meta[key], it) for key in sorted({r["page"] for r in items})}
    out = []
    for k, name in enumerate(["zl", "it"]):
        for split in (False, True):
            rng = random.Random(159)
            data = []
            for row in items:
                original = pages[row["page"]][k][int(row["line"])-1:]
                body = ".".join(s.strip() for key, s in original)
                words = grid.words_of(body, split)[:18]
                if not split:
                    assert " ".join(words) == row[name]
                data.append(dict(page=row["page"], zl=" ".join(words)))
            changed = sum(a[name]!=b["zl"] for a, b in zip(items, data))
            lost = sum(sum((Counter(a[name].split())-Counter(b["zl"].split())).values())
                       for a, b in zip(items, data))
            assert all(len(row["zl"].split()) == 18 for row in data)
            for trial in range(101):
                sample = []
                for r in data:
                    w = r["zl"].split()
                    if trial:
                        rng.shuffle(w)
                    sample.append(dict(page=r["page"], zl=" ".join(w)))
                n, hits = swap.count(sample, set())
                out.append([name.upper(), "Separate" if split else "Join", changed, lost, trial, n, hits,
                            f"{100*hits/n:.3f}"])
            print(out[-101], min(float(r[-1]) for r in out[-100:]), max(float(r[-1]) for r in out[-100:]))
    with (grid.ROOT / "meaning/star-doubt.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("copy spaces changed lost trial pairs points percent".split())
        writer.writerows(out)


if __name__ == "__main__":
    main()
