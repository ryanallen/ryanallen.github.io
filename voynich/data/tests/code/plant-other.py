"""Compare the plant writer with its three optional choices on and off."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

together = importlib.import_module("first-together")
warm = together.warm
long = warm.long


def measure(words, starts):
    n, _, _, once, _, local, pairs, _, same, _, repeat = together.counts(words, starts)
    lengths = {k: long.unused.shape(w)[1] for k, w in words.items()}
    other = np.array([v for k, v in lengths.items() if k not in starts])
    counts = Counter(words.values())
    gaps = [abs(lengths[p, line, 0]-lengths[p, line, 1]) for p, line, i in starts
            if (p, line, 1) in words]
    return [len(words), n, pairs, len(gaps), local, repeat, once, other.mean(),
            100*np.mean(other == 1), 100*np.mean(other >= 7),
            100*sum(v == 1 for v in counts.values())/len(counts),
            100*sum(v for w, v in counts.most_common(10))/len(words), same,
            100*np.mean(np.array(gaps) >= 3)]


def rows():
    tables, real, starts = long.layout()
    t, w, s = warm.subset(tables, "Plants", real, starts)
    pages = [p[0] for p in t["pages"][2:]]
    assert len(set(pages)) == len(pages) == 78 and len(s) == 141
    parts = {"All": set(pages), "First": set(pages[:39]), "Last": set(pages[39:])}

    def split(words, rule, seed):
        return [[part, rule, seed, *measure({k:v for k,v in words.items() if k[0] in subset},
                                           {k for k in s if k[0] in subset})]
                for part, subset in parts.items()]

    yield from split(w, "Book", "-")
    yield from generate(t, w, split, 558000)


def generate(t, w, split, first):
    base = warm.display_code(long.node)
    key = "new Writer(T,seed+index)"
    show = "lines.push(...w.page(index)"
    assert base.count(key) == base.count(show) == 1
    active = base.replace(key, "new Writer(T,seed+index,{longStart:true,secondTurn:true})")
    active = active.replace(show, "w.p.earlierPairs=true;" + show)

    def run(pair):
        seed, rule = pair
        out = warm.generate(t, seed, "Usual", w, active if rule == "Three" else base)
        return split(out, rule, seed)

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(run, [(first+i*100, rule) for i in range(12) for rule in ("Usual", "Three")]):
            yield from batch


if __name__ == "__main__":
    test = {("a","l",0):"aaaa", ("a","l",1):"a", ("a","l",2):"a",
            ("a","l",4):"a", ("b","l",0):"a", ("b","l",1):"a", ("a","m",0):"a"}
    m = measure(test, {("a","l",0), ("b","l",0)})
    assert m[:4] == [7, 2, 3, 2] and np.allclose(m[7:], [1,100,0,50,100,200/3,50])
    data = list(rows())
    with (grid.ROOT / "meaning/plant-other.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("part rule seed words starts pairs eligible local repeat once length short long rare top same gap".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    for part in ("All", "First", "Last"):
        a, b, c = [np.array([r[3:] for r in data if r[:2] == [part, name]]) for name in ("Book", "Usual", "Three")]
        assert np.all(a[:, :4] == b[:, :4]) and np.all(a[:, :4] == c[:, :4])
        print(part, a[0].round(4), b.mean(0).round(4), c.mean(0).round(4), sep="\n")
        d = abs(c-a)-abs(b-a)
        print("closer", (d<0).sum(0), "farther", (d>0).sum(0))
