"""Test a preference for familiar spellings in invented plant pages."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import json
import mmap
import subprocess
import numpy as np
import grid

base = importlib.import_module("pages-writer")
groups = base.sample()
variants = [(x, y) for y in (1, 2) for x in (0, .12, .24)]
node = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T, seed, bias, copy} = JSON.parse(fs.readFileSync(0,'utf8'));
const w = new Writer(T, seed);
const fresh = w.freshPage;
w.freshPage = function(info, n) {
  const target = info.hand === '1' && info.section === 'herbal';
  this.mood -= target ? bias : 0;
  this.p.r_copy = T.settings.r_copy * (target ? copy : 1);
  return fresh.call(this,info,n);
};
const out = {};
T.pages.forEach(([key], at) => {out[key] = w.page(at).flatMap(line => line.ws);});
process.stdout.write(JSON.stringify(out));
"""


def tables():
    with (grid.ROOT/"web/site/data/fake-tables.json").open("rb") as fp:
        with mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ) as m:
            end = m.find(b',"pages":[')
            assert end > 0
            shared = json.loads(m[:end]+b'}')
    assert not set(shared) & {"pages", "lines"}
    layouts = {p:[] for p in base.use}
    for row in grid.read_voynich():
        key = row["page"]
        if key not in layouts or row["unit"]!="P" or row["sequence"]:
            continue
        n = sum(w.isalpha() for w in grid.words_of(row["body"], False))
        if n:
            layouts[key].append([n, int(row["start"]), int(row["end"]), [], row["locus"]])
    for name, sheets in groups.items():
        pages, lines = [], []
        for ps in sheets:
            for key in ps:
                hand, lang, section, _, seq = base.meta[key]
                part = {"H":"herbal", "B":"biological", "S":"stars"}[section]
                assert hand+" "+part in shared["part"]
                assert sum(r[0] for r in layouts[key]) == len(base.words[key])
                pages.append([key, tuple(ps), lang, hand, part, seq])
                lines.append(layouts[key])
        order = sorted(range(len(pages)), key=lambda i:pages[i][-1])
        yield name, dict(shared, pages=[[pages[i][0], pages[i][1][0], *pages[i][2:5]] for i in order],
                         lines=[lines[i] for i in order])


def measures(name, pages):
    shared, lead, repeats, kinds = base.scores(groups[name], pages, None, 1)
    ps = [pages[p] for sheet in groups[name] for p in sheet]
    counts = Counter(w for ws in ps for w in ws)
    n = sum(counts.values())
    eq = sum(x==y for ws in ps for x,y in zip(ws,ws[1:]))
    chance = sum(sum(v*(v-1) for v in Counter(ws).values())/len(ws) for ws in ps)
    return np.array([repeats, shared, lead, kinds, 100*max(counts.values())/n,
                     100*eq/(n-len(ps)), 100*chance/(n-len(ps)),
                     sum(len(w)*v for w,v in counts.items())/n])


def make(job):
    name, settings, seed, bias, copy = job
    args = dict(T=settings, seed=seed, bias=bias, copy=copy)
    raw = subprocess.check_output(["node","--no-warnings","--input-type=module","-e",node],
                                  cwd=grid.ROOT, input=json.dumps(args).encode())
    pages = json.loads(raw)
    assert all(len(ws)==len(base.words[p]) for p,ws in pages.items())
    return measures(name,pages), raw


def rows():
    settings = dict(tables())
    target = "Plant 1"
    goal = measures(target,base.words)
    for name in sorted(groups):
        yield [name, "Book", "-", "-", "-"], measures(name,base.words)
    with ThreadPoolExecutor(3) as pool:
        def batch(name, seeds, options, phase):
            jobs = [(name, settings[name], seed, *option) for seed in seeds for option in options]
            values = []
            for job,(m, raw) in zip(jobs, pool.map(make, jobs)):
                if name!=target:
                    if job[3:]==(0,1):
                        ref=raw
                    assert raw==ref
                values.append(([name,phase,*job[2:]],m))
            return values
        fit = batch(target,range(50900,50910),variants,"Choose")
        def error(opt):
            values = np.mean([m for key,m in fit if tuple(key[3:])==opt],axis=0)
            print("Choose",opt,values.round(4),flush=True)
            return sum(abs(values[:2]-goal[:2]))
        best = min(variants,key=error)
        print("Book",goal.round(4),"Pick",best,flush=True)
        yield from fit
        options = [(0,1),best] if best!=(0,1) else [(0,1)]
        test = batch(target,range(50910,50930),options,"Check")
        yield from test
        for opt in options:
            v = np.stack([m for key,m in test if tuple(key[3:])==opt])
            print("Check",opt,v.mean(axis=0).round(4),flush=True)
        for name in sorted(set(groups)-{target}):
            yield from batch(name,range(50910,50912),options,"Unchanged")


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/writer-favorites.tsv").open("w",encoding="utf8",newline="") as out:
        wr = csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("group stage seed bias copy repeats shared lead types top same chance length".split())
        for key,values in data:
            wr.writerow(key+[round(float(x),6) for x in values])
