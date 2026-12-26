"""Test a choice between two opening words as the browser writer writes."""
from collections import defaultdict
import csv
import importlib
import json
import mmap
import subprocess

import grid
import numpy as np

unused = importlib.import_module("first-unused")
again = importlib.import_module("first-again")
once = unused.once

node = r"""
import fs from 'node:fs';
import {Writer,letters} from './web/site/fake.js';
const {T, seed, rule} = JSON.parse(fs.readFileSync(0, 'utf8'));
const w = new Writer(T,seed);
const invent = w.inventWord;
let changes = 0;
w.inventWord = function(...args) {
  const word = invent.apply(this,args);
  const [line,i] = args;
  if (rule==='Usual' || !line.ps || i || line.n<2) return word;
  const state = this.state, spare = this.spare;
  this.state = (state ^ 0x94d049bb) >>> 0;
  const signs = letters(word);
  try {
    for (let j=0; j<8; j++) {
      const other = invent.apply(this,args), parts = letters(other);
      if (parts[0]!==signs[0]) continue;
      if (rule==='Coin' ? this.random()<.5 : parts.length>signs.length) {
        if (other!==word) changes++;
        return other;
      }
      break;
    }
    return word;
  } finally {
    this.state = state;
    this.spare = spare;
  }
};
const lines=T.pages.flatMap((p,i)=>w.page(i).map(l=>l.ws));
process.stdout.write(JSON.stringify({changes,lines}));
"""


def layout():
    with (grid.ROOT/"web/site/data/fake-tables.json").open("rb") as fp:
        with mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ) as m:
            end = m.find(b',"pages":[')
            assert end > 0
            tables = json.loads(m[:end]+b'}')
    assert not set(tables) & {"pages", "lines"}
    kinds = dict(H="herbal", B="biological", S="stars", A="astro", Z="astro",
                 P="pharmaceutical", C="cosmological", T="text_only")
    seq = {r["page"]: int(r["seq"]) for r in grid.read_tsv(grid.ORDERS) if r["order"] == "present"}
    by = defaultdict(list)
    starts, real = set(), {}
    for row in grid.read_voynich():
        p, l = row["page"], row["locus"]
        assert p in once.meta
        if row["unit"]!="P" or row["sequence"] or not once.meta[p]["hand"].isdigit():
            continue
        ws = grid.words_of(row["body"], False)
        if not ws:
            continue
        by[p].append([len(ws), int(row["start"]), int(row["end"]), [], l])
        for i, w in enumerate(ws):
            if w.isalpha():
                assert (p, l, i) not in real
                real[p, l, i] = w
                if i == 0 and row["start"]:
                    starts.add((p, l, i))
    pages, lines = [], []
    for p in sorted(by, key=seq.get):
        r = once.meta[p]
        pages.append([p, r["sheet"], r["currier"] or "*", r["hand"], kinds[r["section"]]])
        lines.append(by[p])
    return dict(tables, pages=pages, lines=lines), real, starts


def generate(tables, seed, rule, real, code=node):
    payload = json.dumps(dict(T=tables, seed=seed, rule=rule), ensure_ascii=True)
    run = subprocess.run(["node", "--input-type=module", "-e", code], cwd=grid.ROOT,
                         input=payload, text=True, encoding="utf8", stdout=subprocess.PIPE, check=True)
    result = json.loads(run.stdout)
    words = {}
    lines = iter(result["lines"])
    for page, layout_lines in zip(tables["pages"], tables["lines"], strict=True):
        for n, _, _, _, l in layout_lines:
            ws = next(lines)
            assert n == len(ws)
            for i, w in enumerate(ws):
                key = page[0], l, i
                if key in real:
                    assert w.isalpha()
                    words[key] = w
    assert next(lines, None) is None and words.keys() == real.keys()
    return words, result["changes"]


def measure(words, starts):
    single, _, other, types, local, _, _ = unused.measure(words, set(words), starts)
    size = np.array([unused.shape(words[k])[1] for k in sorted(starts)])
    return [len(starts), size.mean(), 100*np.mean(size>=7), single, again.count(starts, words), other, types, local]


def rows():
    tables, real, starts = layout()
    print("Working pages", len(tables["pages"]), len(real), flush=True)
    yield ["Book", "-", 0, *measure(real, starts)]
    for seed in range(54200, 54208):
        for rule in ("Usual", "Coin", "Longer"):
            words, changed = generate(tables, seed, rule, real)
            yield [rule, seed, changed, *measure(words, starts)]
        print(seed, flush=True)


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/first-long.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed changes starts length long once again other types local".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    print(data[0])
    scores = {}
    for rule in ("Usual", "Coin", "Longer"):
        values = np.array([r[2:] for r in data[1:] if r[0] == rule])
        print(rule, values.mean(axis=0).round(3))
        scores[rule] = abs(values[:,2:] - np.array(data[0][4:]))
    for base in ("Usual", "Coin"):
        wins = scores["Longer"] < scores[base]
        print(base, wins.sum(axis=0), wins[:,:4].all(axis=1).sum())
