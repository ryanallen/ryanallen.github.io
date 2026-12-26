"""Compare the same page names and pages selected afresh in invented writing."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

aside = importlib.import_module("star-set-aside")
sites = aside.sites
word = sites.word
code = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T,seed} = JSON.parse(fs.readFileSync(0,'utf8'));
const w=new Writer(T,seed);
const lines=T.pages.map((p,i)=>w.page(i)).slice(2).flatMap(page=>page.map(l=>l.ws));
process.stdout.write(JSON.stringify({lines}));
"""


def rows():
    sheets,chosen = aside.setup()
    warm = sites.other.around.warm
    t,w,starts = warm.long.layout()
    t,w,_ = warm.subset(t,"Stars",w,starts)
    _,_,source,_,_ = next(sites.sources())
    assert sheets.keys()<=source.keys() and sheets.keys()<={p[0] for p in t["pages"][2:]}
    def report(name,seed,pages,skip):
        own = {p for p,ls in pages.items() if any(a==b==word for _,_,line in ls for a,b in zip(line,line[1:]))}
        gone = skip|{l for ls in pages.values() for l,_,a in ls if word in a}
        values = {p:aside.measure(pages[p],gone) for p in sheets}
        out = []
        for rule,selection in [("Fixed",chosen),("Own",own)]:
            valid = bool(selection) and len(selection)<len(values) and all(values.values())
            diff = [0.]*3
            if valid:
                a,b = [np.mean([v[2:] for p,v in values.items() if (p in selection)==use],axis=0)
                       for use in (True,False)]
                diff = a-b
            out.append([name,seed,rule,len(selection),len(selection&chosen),int(valid),*[round(x,8) for x in diff]])
        return out
    names = {l for p in sheets for l,_,a in source[p]}
    exclude = {l for _,_,d in sites.readings.copies(names) for l,a in d.items() if word in a}
    real = {p:source[p] for p in sheets}
    ref = report("Book",0,real,exclude)
    assert abs(ref[0][6]+11.35053)<.00001 and ref[0]==ref[1][:2]+["Fixed"]+ref[1][3:]
    yield from ref
    def trial(seed):
        fake = warm.generate(t,seed,"Usual",w,code)
        rng = random.Random(seed)
        made,mixed = defaultdict(list),defaultdict(list)
        for p in sheets:
            bag = [u for _,_,a in source[p] for u in a]
            rng.shuffle(bag)
            it = iter(bag)
            for l,i,a in source[p]:
                made[p].append((l,i,[fake[p,l,j] for j in range(i-1,i-1+len(a))]))
                mixed[p].append((l,i,[next(it) for _ in a]))
            assert next(it,None) is None
        return report("Maker",seed,made,set())+report("Mixed",seed,mixed,set())
    with ThreadPoolExecutor(3) as pool:
        for group in pool.map(trial,[679000+100*i for i in range(32)]):
            yield from group


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-made-up.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed rule chosen shared valid variety adjacent near".split())
        wr.writerows(data)
    print(data[0])
    for i in range(2,6):
        a = np.array([r[3:] for r in data[i::4] if r[5]])
        print(data[i][:3],len(a),a.mean(0).round(5),sum(a[:,3]<=data[0][6]),sum(a[:,3]<0))
