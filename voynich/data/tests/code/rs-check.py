"""Compare r and s with all final letters and with artificial disagreements.

    python tools/rs-check.py sources/corpora
"""
from collections import Counter
import csv
import importlib
import random
from statistics import mean
import grid

rs = importlib.import_module("rs-endings")


def simulate(items,rng):
    # Keep each disputed location. Pick another ending by its frequency.
    pool = [x for k,x,y in items]
    choices = {x:[z for z in pool if z!=x] for x in "rs"}
    source = [x for k,x,y in items if x in "rs" and x!=y]
    target = {"r":"s","s":"r"}
    return [sum(rng.choice(choices[x])==target[x] for x in source) for i in range(5000)]


def main():
    rng = random.Random(230)
    keys = rs.readers.t.DEV
    lines = [r for r in grid.read_voynich() if r["page"] in keys and not r["sequence"] and r["unit"] in ("P","L")]
    original = {r["locus"]:r for r in lines}
    assert len(original)==len(lines)
    rows = []
    for name,file in [("Takahashi","IT2a-n.txt"),("Reference","RF1b-e.txt")]:
        lines = list(rs.readers.read(file,keys))
        other = {r["locus"]:r for r in lines}
        assert len(other)==len(lines)
        for tag,unit,strict in [("Labels","L",False),("Paragraphs","P",False),
                                ("Neighbors agree","P",True)]:
            items = rs.shared(original,other,unit,strict)
            counts = Counter("".join(sorted([x,y])) for k,x,y in items if x!=y)
            scores = simulate(items,rng)
            winner = max(n for w,n in counts.items() if w!="rs")
            runner = ", ".join(sorted(w for w in counts if w!="rs" and counts[w]==winner))
            rows.append([name,tag,sum(counts.values()),counts["rs"],runner,winner,
                         f"{mean(scores):.3f}",max(scores),sum(n>=counts["rs"] for n in scores)])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/rs-check.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy unit changed rs next number expected peak high".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
