"""Choose a writer on one, three or six examples and test it on all others.

    python tools/maker-sets.py sources/corpora
"""
from collections import Counter
import csv
from itertools import combinations
from pathlib import Path
from statistics import mean

folder = Path(__file__).resolve().parents[1]/"meaning"


def main():
    with (folder/"maker-split.tsv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    seeds = sorted(set(r["seed"] for r in rows))
    names = ["Usual","Separate","Separate and favor B"]
    lookup = {(r["seed"],r["version"]):[float(r[k]) for k in ("previous","repeats")] for r in rows}
    assert len(seeds)==12 and len(lookup)==len(rows)==36
    data = []
    for count in (1,3,6):
        totals = []
        picked = Counter()
        for group in combinations(seeds,count):
            remaining = [n for n in seeds if n not in group]
            scores = [mean(lookup[n,k][0] for n in group) for k in names]
            top = [k for k,x in zip(names,scores) if x==min(scores)]
            assert len(top)==1
            winner, = top
            picked[winner] += 1
            for n in remaining:
                a,b = lookup[n,winner]
                totals.append([a,b,*[int(x==min(lookup[n,k][i] for k in names))
                                      for i,x in enumerate((a,b))]])
        assert sum(picked.values())*(12-count)==len(totals)
        data.append([count,sum(picked.values()),*[picked[k] for k in names],
                     *[f"{mean(col):.6f}" for col in zip(*totals)]])
    assert all(len(set(lookup[n,k][i] for k in names))==3 for i in range(2) for n in seeds)
    data.append([0,1,0,0,0,*[f"{mean(col):.6f}" for col in zip(*lookup.values())],"0.333333","0.333333"])
    print(*data,sep="\n")
    with (folder/"maker-sets.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("n groups usual separate above old repeats first second".split())
        writer.writerows(data)


if __name__=="__main__":
    main()
