"""Check common neighbors across two sections of meaningless writing."""
import csv
import importlib
import json
import subprocess
import grid

cross = importlib.import_module("plant-star-next")
script = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T,seed} = JSON.parse(fs.readFileSync(0,'utf8'));
const w=new Writer(T,seed);
process.stdout.write(JSON.stringify(T.pages.map((p,i)=>w.page(i).map(l=>l.ws))));
"""


def samples(starts):
    t,_,_ = cross.warm.long.layout()
    groups = cross.ids(t)
    pos = {p[0]:i for i,p in enumerate(t["pages"])}
    use = [pos[p] for pages in groups for p in pages]
    table = dict(t,**{k:[t[k][i] for i in use] for k in ("pages","lines")})
    for seed in starts:
        run = subprocess.run(["node","--no-warnings","--input-type=module","-e",script],
                             cwd=grid.ROOT,input=json.dumps(dict(T=table,seed=seed)),
                             text=True,encoding="utf8",stdout=subprocess.PIPE,check=True)
        pages = json.loads(run.stdout)
        assert [[len(ws) for ws in page] for page in pages]==[[r[0] for r in a] for a in table["lines"]]
        yield seed,[[ws for page in group for ws in page] for group in (pages[:80],pages[80:])]


def rows():
    for seed,data in samples(range(855000,857400,100)):
        for (side,group),vals in cross.tally(data,0).items():
            base,hits,doubles = vals[0]
            assert base
            yield [seed,side,group,base,hits,doubles,round(100*hits/base,5)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-writer.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("run side group eligible hits doubles rate".split())
        wr.writerows(data)
    for side in ("Right","Left"):
        for group in ("All","Rare"):
            sub = [r for r in data if r[1:3]==[side,group]]
            print(side,group,[(min(v),round(sum(v)/len(v),2),max(v)) for v in zip(*[r[3:] for r in sub])])
