"""Try copying more often and closer to the same spot with the site's Writer.

    python tools/maker-try.py sources/corpora SCRATCH

SCRATCH is a directory outside the repository. Only working leaves are generated.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import json
from pathlib import Path
import re
import statistics as st
import subprocess
import sys

maker = importlib.import_module("maker-lines")
root = maker.grid.ROOT
options = {"Usual": {}, "More": {"r_copy": .05}, "Most": {"r_copy": .07},
           "Closer": {"side": 1.5}, "More and closer": {"r_copy": .05, "side": 1.5}}

node = r"""
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const params=JSON.parse(fs.readFileSync(0, 'utf8'));
const keys=new Set(params.keys);
const T=JSON.parse(fs.readFileSync('web/site/data/fake-tables.json','utf8'));
const w=new Writer(T,params.seed,params.option);
let output='';
T.pages.forEach(([key],i)=>{
  if(!keys.has(key))return;
  for(const line of w.page(i)) {
    const words=line.ws.map((v,j)=>(line.gaps.has(j)?'<->':'')+v).join('.').replaceAll('.<->','<->');
    output+='<'+line.locus+'> '+(line.start?'<%>':'')+words+(line.end?'<$>':'')+'\n';
  }
});
fs.writeFileSync(params.out,output);
"""


def make(job):
    keys, name, seed, out = job
    subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", node], cwd=root,
                   input=json.dumps(dict(keys=keys, seed=seed, option=options[name], out=str(out))),
                   text=True, check=True)
    pages = maker.made(out, set(keys))
    assert set(pages) == set(keys), (len(pages), len(keys))
    return name, seed, pages


def counts(pages, groups):
    return [float(v) for style, group in groups.items()
            for v in maker.measure("", style, [pages[k] for k in group])[8:11]]


def compare(stage, odd, names, seeds, scratch, data):
    use, real = maker.working()
    keys = [k for k in use if (86 if k=="fRos" else int(re.match(r"f(\d+)", k)[1]))%2==odd]
    groups = {style: [k for k in keys if use[k]==style] for style in "AB"}
    goal = counts(real, groups)
    data.append([stage, "Voynich (ZL)", 0, *goal, "0.000"])
    print(stage, goal, flush=True)
    results = defaultdict(list)
    jobs = [(keys, name, seed, scratch/f"writer-{list(options).index(name)}-{seed}.txt")
            for name in names for seed in seeds]
    with ThreadPoolExecutor(3) as worker:
        for name, seed, pages in worker.map(make, jobs):
            got = counts(pages, groups)
            error = st.mean(abs(x-y)/(.1*y if i%3==0 else 1) for i, (x, y) in enumerate(zip(got, goal)))
            data.append([stage, name, seed, *got, f"{error:.5f}"])
            results[name].append(error)
    print({n: round(st.mean(v), 5) for n, v in results.items()}, flush=True)
    return min((name for name in names if name != "Usual"), key=lambda n: st.mean(results[n]))


def main():
    scratch = Path(sys.argv[2]).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    data = []
    best = compare("Odd leaves", 1, list(options), range(17800, 17806), scratch, data)
    compare("Even leaves", 0, ["Usual", best], range(17900, 17912), scratch, data)
    with (root/"meaning/maker-try.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("leaves version seed rate_a near_a far_a rate_b near_b far_b error".split())
        writer.writerows(data)


if __name__ == "__main__":
    main()
