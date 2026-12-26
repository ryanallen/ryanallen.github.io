"""Compare nested choices of page groups in the same invented books."""
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

even = importlib.import_module("star-even")


def compare(pages,sheets):
    words = {p:[w for _,_,a in pages[p] for w in a] for p in sorted(sheets)}
    vals = even.scores(words,200)
    kept = defaultdict(list)
    for group,x in vals.items():
        if len({sheets[p] for p in group})==1:
            kept[sheets[group[0]]].append(x)
    scores = {s:mean(a) for s,a in sorted(kept.items())}
    variety = {p:even.draw.match.expected(Counter(a),200) for p,a in words.items()}
    means = {s:mean(variety[p] for p in sheets if sheets[p]==s) for s in scores}
    best = max(scores,key=scores.get)
    high = max(means,key=means.get)
    other = mean(v for s,v in scores.items() if s!=best)
    trio = max(max(a) for a in kept.values())
    assert max(vals.values())>=trio>=scores[best]-1e-10
    return [*[round(x,7) for x in (max(vals.values()),trio,scores[best],scores[best]-other)],
            best,high,round(means[high],7),int(high==best)]


def rows():
    fake = even.draw.match.fake
    sheets,_,trial = fake.context()
    first = {int(r["seed"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-even.tsv") if r["source"]=="Shared"}
    second = {int(r["seed"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-whole.tsv") if r["source"]=="Shared"}
    assert len(first)==len(second)==32 and not set(first)&set(second)
    yield ["Book",0,*compare(trial(("Book",0)),sheets)]
    def run(seed):
        a = compare(trial(("Shared",seed)),sheets)
        if seed in first:
            assert a[0]==float(first[seed]["high"])
        else:
            assert a[1:4]==[float(second[seed][k]) for k in ("trio","high","lead")]
        return ["First" if seed in first else "Second",seed,*a]
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,sorted([*first,*second]))


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-choices.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("set seed any trio high lead best rich count same".split())
        wr.writerows(data)
    print(data[0])
    for group in (data[1:33],data[33:]):
        good = [r for r in group if r[4]>=data[0][4] and r[5]>=data[0][5]]
        print(group[0][0],[sum(r[i]>=data[0][i] for r in group) for i in (2,3,4,5,8,9)],
              len(good),sum(r[9] for r in good),sum(r[9] and r[8]>=data[0][8] for r in good))
