"""Compare the inner and outer pairs of bath pages in invented books."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import product
import json
import subprocess
import numpy as np
import grid

fav = importlib.import_module("writer-favorites")
base = fav.base
sheets = fav.groups["Baths"]
keys = {p for sheet in sheets for p in sheet}
labels = [key for key, section, pages in base.selected if section=="B"]
assert len(labels)==len(sheets)==4 and len(keys)==16
rules = ["Usual","Clear memory","No preference","Both","Trade layouts"]

node = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T,seed,clear,flat} = JSON.parse(fs.readFileSync(0,'utf8'));
const w = new Writer(T, seed);
const fresh = w.freshPage;
w.freshPage = function(info, n) {
  if (clear) {this.after.clear();this.trail=null;}
  if (flat) this.mood=0;
  return fresh.call(this,info,n);
};
const out = {};
T.pages.forEach(([key], at) => {out[key] = w.page(at).flatMap(line => line.ws);});
process.stdout.write(JSON.stringify(out));
"""


def measure(pages):
    return np.array([base.scores([ps],pages,None,1)[1] for ps in sheets])


def trade(T):
    index = {page[0]:i for i,page in enumerate(T["pages"])}
    assert set(index)==keys
    lines = T["lines"].copy()
    for a,b,c,d in sheets:
        for i,j in ((index[a],index[b]),(index[c],index[d])):
            lines[i],lines[j]=lines[j],lines[i]
    return dict(T,lines=lines)


def make(job):
    t, seed, rule = job
    opts = dict(T=t,seed=seed,clear=rule in ("Both","Clear memory"),
                flat=rule in ("Both","No preference"))
    raw = subprocess.check_output(["node","--no-warnings","--input-type=module","-e",node],
                                  cwd=grid.ROOT,input=json.dumps(opts).encode())
    pages = json.loads(raw)
    assert set(pages)==keys
    assert all(len(pages[p[0]])==sum(r[0] for r in ls) for p,ls in zip(t["pages"],t["lines"]))
    return measure(pages)


def rows():
    original = measure(base.words)
    print(labels,original,flush=True)
    yield "Book",0,original
    for i in range(16):
        yield "Earlier fakes",i+1,measure(base.fake(base.path/f"web_{i}.txt"))
    T = dict(fav.tables())["Baths"]
    swap = trade(T)
    assert trade(swap)==T
    jobs = [(swap if r=="Trade layouts" else T, seed, r)
            for seed in range(51000,51020) for r in rules]
    with ThreadPoolExecutor(3) as pool:
        for (_,seed,rule),m in zip(jobs,pool.map(make,jobs)):
            yield rule,seed,m


if __name__=="__main__":
    data = list(rows())
    signs = np.array(list(product([-1,1],repeat=4)))
    def flips(v):
        return int(np.sum(np.abs(signs@v)>=abs(v.sum())-1e-9))
    with (grid.ROOT/"meaning/bath-inside.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("version number first second third fourth lead flips".split())
        for rule,seed,m in data:
            wr.writerow([rule,seed,*np.round(m,6),round(m.mean(),6),flips(m)])
        for rule in ["Earlier fakes"]+rules:
            v = np.array([m for r,_,m in data if rule==r])
            avg = v.mean(axis=0)
            print(rule,avg.round(3),round(avg.mean(),4),v.mean(axis=1).min().round(3),
                  v.mean(axis=1).max().round(3),sum(v.mean(axis=1)>data[0][2].mean()),flips(avg))
            wr.writerow([rule,"Mean",*np.round(avg,6),round(avg.mean(),6),flips(avg)])
