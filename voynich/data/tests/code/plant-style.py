"""Separate shared word preferences from shared sign preferences in a fake book."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import numpy as np

import grid

run = importlib.import_module("plant-run")
other = run.other
node = run.node.replace("const lines=[];", """
const lines=[], first = new Map();
w.sheets.set = function(key, fresh) {
  if(!first.has(key)) first.set(key, fresh);
  const same = first.get(key);
  const style = rule==='Both' || rule==='Signs' ? same : fresh;
  const mood = rule==='Both' || rule==='Words' ? same.mood : fresh.mood;
  return Map.prototype.set.call(this, key, {...style,mood});
};
""").replace("if (rule==='Fresh') w.sheets.clear();", "w.sheets.clear();")
rules = ["Fresh", "Words", "Signs", "Both"]


def evaluate(pages, starts):
    compare = run.sheet_test(pages)

    def score(words):
        _, _, actual, mixed, gain, *_ = compare(words)
        by = defaultdict(list)
        sizes = []
        for key, word in words.items():
            by[key[0]].append(word)
            if key not in starts:
                sizes.append(other.long.unused.shape(word)[1])
        x = [run.ten.forty.reuse(ws,40) for ws in by.values()]
        common = run.ten.measure(words, pages)
        return [gain, actual, mixed, np.mean(x), np.std(x), np.mean(sizes),
                (common[0]+common[3])*1.25]
    return score


def rows():
    tables, real, starts = other.long.layout()
    t, w, s = other.warm.subset(tables, "Plants", real, starts)
    pages = [(p[0],p[1]) for p in t["pages"][2:]]
    score = evaluate(pages, s)
    yield ["Book","-",*score(w)]

    def trial(pair):
        seed, rule = pair
        out = other.warm.generate(t, seed, rule, w, node)
        if seed == 563000 and rule == "Fresh":
            assert out == other.warm.generate(t, seed, rule, w, run.node)
        return [rule, seed, *score(out)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial, [(563000+i, rule) for i in range(20) for rule in rules])


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/plant-style.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed gain actual mixed mean spread length common".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print(data[0])
    v = {rule: np.array([r[2:] for r in data if r[0]==rule]) for rule in rules}
    for rule in rules:
        print(rule, np.median(v[rule],axis=0).round(4))
    for a,b in [("Words","Fresh"),("Signs","Fresh"),("Both","Signs"),("Both","Words")]:
        d = v[a]-v[b]
        print(a,b,np.median(d,axis=0).round(4),(d>0).sum(0))
