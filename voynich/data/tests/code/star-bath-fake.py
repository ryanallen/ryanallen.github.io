"""Run the folded sheet comparisons on paired books of meaningless writing."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import groupby
from statistics import mean

import grid

okee = importlib.import_module("star-okee")
split = importlib.import_module("star-sheet-split")
prior = okee.prior
sites = prior.once.sites
warm = sites.other.around.warm
code = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T,seed,rule}=JSON.parse(fs.readFileSync(0,'utf8'));
const w=new Writer(T,seed);
w.p.starEndings=rule==='Both';
const lines=T.pages.map((p,i)=>w.page(i)).slice(2).flatMap(page=>page.map(l=>l.ws));
process.stdout.write(JSON.stringify({lines}));
"""


def context():
    t,w,_ = warm.long.layout()
    gaps = sites.other.around.check.marks(t,w)
    take = [i for i,p in enumerate(t["pages"]) if p[2]=="B" and p[4] in ("biological","stars")]
    assert len(take)==30 and take[0]>=2
    use = [take[0]-2,take[0]-1,*take]
    tables = dict(t,**{key:[t[key][i] for i in use] for key in ("pages","lines")})
    sheets = {p[0]:p[1] for p in tables["pages"][2:]}
    bath = {p[0] for p in tables["pages"][2:] if p[4]=="biological"}
    assert set(list(sheets)[:16])==bath
    keep = {}
    for (p,*_),lines in zip(tables["pages"][2:],tables["lines"][2:],strict=True):
        keep[p] = []
        for n,_,_,_,l in lines:
            if (p,l) in gaps:
                continue
            for clear,g in groupby([(p,l,i) for i in range(n)],key=w.__contains__):
                if clear:
                    line = list(g)
                    if len(line)>=3:
                        keep[p].append(line)
    words = {k:w[k] for parts in keep.values() for line in parts for k in line}
    def pack(values):
        return {p:[[values[k] for k in line] for line in a] for p,a in keep.items()}
    check = {p:a for _,s,space,mode,pages in prior.once.samples() if (s,space,mode)==("ZL","Closed","Plain")
             for p,a in pages.items() if p in sheets}
    assert pack(words)==check
    def trial(seed,rule):
        return pack(warm.generate(tables,seed,rule,words,code)) if seed else pack(words)
    return trial,sheets,bath


def report(pages,sheets,bath):
    a,b = [prior.choices({p:v for p,v in pages.items() if (p in bath)==side},None,sheets) for side in (True,False)]
    data = okee.counts(pages,sheets)
    left = {sheets[p] for p in bath}
    n,score,equal = split.compare(a,b,"-")
    _,other,_ = split.compare(a,b,"okee")
    keys = okee.eligible(data)
    ranks = {x:okee.wins(data,x,left) for x in keys}
    best = max((abs(x-8) for x in ranks.values()),default=-1)
    return [n,round(float(100*score),6),round(float(100*equal),6),round(float(100*other),6),
            *a.get("okee",(0,0)),*b.get("okee",(0,0)),len(keys),ranks.get("okee",-1),best]


def rows():
    trial,sheets,bath = context()
    target = report(trial(0,"Book"),sheets,bath)
    assert target[:3]==[32,15.218032,6.364968] and target[4:]==[32,14,33,80,6,16,8]
    yield ["Book",0,*target]
    def pair(seed):
        a,b = [trial(seed,r) for r in ("Usual","Both")]
        assert all(a[p]==b[p] for p in bath)
        return [[rule,seed,*report(pages,sheets,bath)] for rule,pages in (("Usual",a),("Both",b))]
    with ThreadPoolExecutor(2) as pool:
        for ab in pool.map(pair,range(749000,752200,100)):
            yield from ab


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-bath-fake.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed common weighted equal other bathdy bathy stardy stary choices wins best".split())
        wr.writerows(data)
    print(len(data),data[0])
    for rule in ("Usual","Both"):
        sub = [r for r in data if r[0]==rule]
        print(rule,len(sub),"as far",[sum(abs(r[i])>=abs(data[0][i]) for r in sub) for i in (3,4,5)],
              "means",[round(mean(r[i] for r in sub),3) for i in range(2,11)],
              "eligible",sum(r[-2]>=0 for r in sub),"okee",sum(r[-2] in (0,16) for r in sub),
              "any",sum(r[-1]==8 for r in sub),"best rank",max(r[-1] for r in sub))
