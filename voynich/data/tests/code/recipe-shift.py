"""Compare forty positions with and without a heading on the same entries."""
import csv
import importlib
import random

import grid

recipes = importlib.import_module("recipe-wide")
wide = recipes.wide


def examine(path):
    entries = []
    for (full,_),(body,offset) in zip(recipes.recipes(path,False),recipes.recipes(path,True),strict=True):
        assert full[offset:]==body
        if len(body)>=40:
            entries.append((full[:40],body[:40],offset))
    if len(entries)<28:
        return
    full,body,offset = zip(*entries[:min(76,len(entries)//4*4)])
    first = wide.score(full)
    target = first[1]
    tests = [("Full",full),("Body",body)]
    if path.stem=="bs1":
        lengths = list(offset)
        random.Random(578).shuffle(lengths)
        wrapped = [w[-(n%40):]+w[:-(n%40)] for w,n in zip(body,lengths)]
        assert all(sorted(a)==sorted(b) for a,b in zip(body,wrapped))
        tests.append(("Shift",wrapped))
    for how,words in tests:
        score = first if how=="Full" else wide.score(words)
        yield [path.stem,how,len(words),sum(n>0 for n in offset),target,sum(target in row for row in words),
               sum(target==row[0] for row in words),score[1],*score[5:]]


if __name__ == "__main__":
    data = [r for p in sorted((grid.ROOT/"sources/corpora/corema").rglob("*.xml")) for r in examine(p)]
    with (grid.ROOT/"meaning/recipe-shift.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("book mode n heads target entries first lead gap all place".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
            if row[0] in ("bs1","er2","sb2","ds1","m11"):
                print(*row)
    a,b = [{r[0] for r in data if r[1]==how and max(r[-2:])<50} for how in ("Full","Body")]
    print(len(a),len(b),"lost",sorted(a-b),"gained",sorted(b-a))
