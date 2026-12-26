"""Compare word lengths by line position with words mixed within their own page."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import numpy as np

import grid

warm = importlib.import_module("first-warm")
node = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T, seed} = JSON.parse(fs.readFileSync(0,'utf8'));
const w = new Writer(T,seed,{longStart:true,secondTurn:true,earlierPairs:true,sheetWords:true});
const lines=[];
for (let i=0;i<T.pages.length;i++) {
  const got=w.page(i);
  if(i>=2) lines.push(...got.map(l=>l.ws));
}
process.stdout.write(JSON.stringify({lines}));
"""


def places(t,w,starts):
    sizes = {(p[0],l):n for p,lines in zip(t["pages"][2:],t["lines"][2:],strict=True)
             for n,_,_,_,l in lines}
    pos, pages = defaultdict(list),defaultdict(list)
    for j,k in enumerate(w):
        p,l,i = k
        if k in starts:
            pos["Paragraph"].append(j)
            continue
        n = sizes[p,l]
        pages[p].append(j)
        pos["Other"].append(j)
        pos["Alone" if n==1 else "First" if not i else "Last" if i==n-1 else "Middle"].append(j)
    return pos,pages


def score(words,pos,pages,seed):
    x = np.array([warm.long.unused.shape(w)[1] for w in words.values()])
    expected = x.astype(float)
    rng = np.random.default_rng(seed)
    samples = np.tile(x,(199,1))
    for indices in pages.values():
        expected[indices] = x[indices].mean()
        samples[:,indices] = rng.permuted(samples[:,indices],axis=1)
    for name,ix in pos.items():
        a = x[ix]
        observed = a.mean()
        mixed = expected[ix].mean()
        delta = abs(observed-mixed)
        asfar = (abs(samples[:,ix].mean(1)-mixed)>=delta-1e-10).sum()
        yield [name,seed,len(ix),observed,mixed,100*(a<=2).mean(),100*(a>=7).mean(),a.sum(),asfar]


def rows():
    tables,real,starts = warm.long.layout()
    t,w,s = warm.subset(tables,"Plants",real,starts)
    pos,pages = places(t,w,s)
    assert len(pages)==78
    yield from score(w,pos,pages,0)

    def trial(seed):
        made = warm.generate(t,seed,"Sheet",w,node)
        assert made.keys()==w.keys()
        return list(score({k:made[k] for k in w},pos,pages,seed))

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,range(583000,583024)):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-size.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("place seed n length mixed short long signs asfar".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
    for name in dict.fromkeys(r[0] for r in data):
        x = np.array([r[2:] for r in data if r[0]==name])
        print(name,x[0].round(4),np.mean(x[1:],0).round(4),np.min(x[1:,1]),np.max(x[1:,1]),
              (x[1:,1]-x[1:,2]).min(),(x[1:,1]-x[1:,2]).max())
