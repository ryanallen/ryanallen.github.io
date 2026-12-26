"""Compare runs of plant pages with shared and independent sheet styles."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import combinations

import grid
import numpy as np

ten = importlib.import_module("plant-ten")
other = ten.other
node = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T, seed, rule} = JSON.parse(fs.readFileSync(0,'utf8'));
const w = new Writer(T,seed,{longStart:true,secondTurn:true,earlierPairs:true});
const lines=[];
for (let i=0;i<T.pages.length;i++) {
  if (rule==='Fresh') w.sheets.clear();
  const got=w.page(i);
  if(i>=2) lines.push(...got.map(l=>l.ws));
}
process.stdout.write(JSON.stringify({lines}));
"""


def sheet_test(pages):
    groups = defaultdict(list)
    for i, (p, sheet) in enumerate(pages):
        groups[sheet].append(i)
    assert len(groups) == 20 and min(map(len, groups.values())) >= 2
    rng = np.random.default_rng(561)
    order = np.tile(np.arange(78), (1000,1))
    for row in order[1:]:
        rng.shuffle(row[:39])
        rng.shuffle(row[39:])
    pairs = [list(combinations(g,2)) for g in groups.values()]
    left, right, weight = np.array([(i,j,1/len(group)) for group in pairs for i,j in group]).T
    a, b = order[:,left.astype(int)], order[:,right.astype(int)]

    def score(words):
        by = defaultdict(list)
        for (page, l, i), w in words.items():
            by[page].append(w)
        x = np.array([ten.forty.reuse(by[p],40) for p,s in pages])
        chor = np.array([ten.contributions(by[p],40).get("chor",0) for p,s in pages])
        d = (np.abs(x[a]-x[b])*weight).sum(axis=1)/len(groups)
        expected = d[1:].mean()
        assert np.isclose(d[0],np.mean([np.mean([abs(x[i]-x[j]) for i,j in group]) for group in pairs]))
        top = ten.measure(words, pages)
        return [x.mean(), x[:39].mean()-x[39:].mean(), d[0], expected, expected-d[0],
                np.mean(d<=d[0]+1e-10), top[7], *top[-2:], chor[:39].mean()-chor[39:].mean()]
    return score


def rows():
    tables, real, starts = other.long.layout()
    t, w, _ = other.warm.subset(tables, "Plants", real, starts)
    pages = [(p[0],p[1]) for p in t["pages"][2:]]
    score = sheet_test(pages)
    yield ["Book", "-", *score(w)]

    def trial(pair):
        seed, rule = pair
        out = other.warm.generate(t, seed, rule, w, node)
        return [rule, seed, *score(out)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial, [(561600+i, rule) for i in range(40) for rule in ("Shared","Fresh")])


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/plant-run.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed mean gap actual mixed gain rate ten lead max chor".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    print(data[0])
    for rule in ("Shared","Fresh"):
        nums = lambda row: row[2:-3]+row[-2:]
        v = np.array([nums(r) for r in data if r[0]==rule])
        print(rule, v.mean(0).round(4), v.min(0).round(4), v.max(0).round(4),
              np.sum(v>=np.array(nums(data[0])),axis=0), sep="\n")
