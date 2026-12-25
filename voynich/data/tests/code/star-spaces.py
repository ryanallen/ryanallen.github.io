"""Check if different spaces alone can explain the differences in the first 18 words.

    python tools/star-spaces.py sources/corpora
"""
from collections import Counter
import csv
import importlib

same = importlib.import_module("star-same")
order = same.order


def classify(a, b):
    if a[:18] == b[:18]:
        return "Same words"
    limit = max(len("".join(a[:18])), len("".join(b[:18])))
    x, y = "".join(a), "".join(b)
    if x[:limit] == y[:limit]:
        return "Different spaces alone suffice"
    return "Other differences too"


def main():
    assert classify(["abc"]*19, ["a", "bc"]*19) == "Different spaces alone suffice"
    assert classify(["abc"]*19, ["axc"]*19) == "Other differences too"
    (_, z), (_, t) = list(order.star_texts())[:2]
    keys = sorted(r["page"] for r in order.grid.read_tsv(order.grid.HOLDOUT)
                  if r["section"] == "S" and r["set"] == "development")
    rows = []
    for key, p, q, a, b in zip(keys, z, t, same.openings(z), same.openings(t)):
        for start in sorted(a.keys() & b.keys()):
            end = a[start][0]
            if end != b[start][0]:
                continue
            x, y = [[w for line, _ in page[start:end] for w in line] for page in (p, q)]
            label = classify(x, y)
            lines, i, j = 0, 0, 0
            while min(i, j) < 18:
                i += len(p[start+lines][0])
                j += len(q[start+lines][0])
                lines += 1
            equal = "".join(x[:i]) == "".join(y[:j])
            if equal:
                assert label != "Other differences too"
            rows.append([key, start+1, " ".join(x[:18]), " ".join(y[:18]), label, lines,
                         "Yes" if equal else "No"])
    assert len(rows) == 62
    print(Counter((r[4], r[6]) for r in rows))
    with (order.grid.ROOT / "meaning/star-spaces.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("page line zl it comparison lines full".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
