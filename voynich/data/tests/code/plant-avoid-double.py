"""Give the most frequent word a smaller chance to come twice in succession."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

doubles = importlib.import_module("plant-doubles")
longer = doubles.longer
inject = """
const source = fs.readFileSync('./web/site/fake.js','utf8');
const first = '        if (firstLine && i > 0 && this.random() < p.p_pf)';
if (source.split(first).length!==2) throw Error('Check writer');
const trial = source.replace(first,`
        if (p.avoidDouble && i>0 && !l.gap.has(i) && w===ws[i-1] &&
            w===T.frequent[sheet][p.avoidDouble-1] && this.random()<2/3) {
          this.trail=null;
          const make = p.tinyGap && l.gap.has(i+1) ? this.pictureWord : this.inventWord;
          w=make.call(this,l,i,tab,A,style,firstLine,lean);
        }
`+first);
const {Writer,letters}=await import('data:text/javascript;base64,'+Buffer.from(trial).toString('base64'));
"""
code = longer.code.replace("import {Writer,letters} from './web/site/fake.js';",inject).replace(
    "w.p.stay=rule==='More'?0.1:0;","w.p.stay=0.1; w.p.avoidDouble=['Usual','First','Second'].indexOf(rule);")
assert "w.p.avoidDouble=" in code and "const trial =" in code


def context():
    t,w,count = longer.direction.ends.visitor.context()
    _,score = longer.memory.mixed.measure(t,w)
    _,_,parts,base = next(doubles.ten.shifts.sources())
    pages = {line:p[0] for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
             for n,_,_,g,line in ls if not g}
    keys = {(line,i):(pages[line],line,i) for _,slots in parts for line,i in slots}
    assert all(w[k]==base[a] for a,k in keys.items())
    t["frequent"] = {}
    for sheet in sorted({p[1] for p in t["pages"][2:]}):
        c = Counter(base[k] for s,slots in parts if s!=sheet for k in slots)
        t["frequent"][sheet] = sorted(c,key=lambda u:(-c[u],u))[:2]
    print(Counter(tuple(v) for v in t["frequent"].values()))
    inside = [(p[0],l,i) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
              for n,_,_,g,l in ls for i in range(1,n-1)
              if i not in g and i+1 not in g and (p[0],l,i) in w]
    def trial(job):
        rule,seed = job
        words = longer.direction.ends.warm.generate(dict(t,on=True),seed,rule,w,code) if seed else w
        a = doubles.measure(parts,{k:words[h] for k,h in keys.items()})
        tiny = sum(len(longer.signs(words[k]))<=2 for k in inside)
        return [rule,seed,a[3],a[8],a[2],a[1],count(words)[6],tiny,score(rule,seed,words)[-1]]
    return trial


def rows():
    trial = context()
    yield trial(("Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(r,674000+100*j) for j in range(16) for r in ("Usual","First","Second")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-avoid-double.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed double other signs copies pairs tiny gain".split())
        wr.writerows(data)
    print(data[0])
    for j in range(1,4):
        a = np.array([row[2:] for row in data[j::3]])
        err = abs(a-data[0][2:])
        print(data[j][0],a.mean(0).round(4),err.mean(0).round(4),err[:,:2].sum(1).mean())
        if j==1:
            usual = err
        else:
            print("Closer",np.sum(err<usual,axis=0),sum(err[:,:2].sum(1)<usual[:,:2].sum(1)))
