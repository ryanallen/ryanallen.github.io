"""Give the displayed plant page a second chance in real or misplaced gaps."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

little = importlib.import_module("plant-little")
around = little.second.around
warm = around.warm
node = """
import fs from 'node:fs';
import {Writer,letters} from './web/site/fake.js';
const {T, seed, rule} = JSON.parse(fs.readFileSync(0,'utf8'));
const lines=[];
for (let at=2;at<T.pages.length;at++) {
  const w=new Writer(T,seed+at,T.on?{longStart:true,secondTurn:true}:{});
  w.below(T.pages.length-2);
  w.page(at-2);
  w.page(at-1);
  w.p.earlierPairs=T.on;
  const usual=w.inventWord;
  if (rule!=='Same') w.inventWord=function(...args) {
    const [l,i]=args, first=usual.apply(this,args);
    if (!i || letters(first).length<=2) return first;
    const take=rule==='Little' ? l.gap.has(i+1) : T.moved[at][this.row].includes(i+1);
    if (!take) return first;
    const state=this.state, spare=this.spare;
    this.state=(state ^ 0x415a63bf) >>> 0;
    try {
      const alt=usual.apply(this,args);
      return letters(alt).length<=2 ? alt : first;
    } finally {
      this.state=state;
      this.spare=spare;
    }
  };
  lines.push(...w.page(at).map(l=>l.ws));
}
process.stdout.write(JSON.stringify({lines}));
"""
rules = ["Same","Moved","Little"]


def relocate(t,seed):
    rng = random.Random(seed)
    return [[rng.sample(range(2,n),sum(j>=2 for j in g)) for n,_,_,g,_ in ls] for ls in t["lines"]]


def context():
    t,w,s = warm.long.layout()
    t,w,s = warm.subset(t,"Plants",w,s)
    t = around.layouts(t,around.check.marks(t,w),0)
    inside,near,last = [],[],[]
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        for n,_,_,g,l in ls:
            for i in range(1,n):
                k = p[0],l,i
                if k in w:
                    (last if i==n-1 else near if i+1 in g else inside).append(k)
    assert len(near)==378 and len(inside)==3673

    def score(words):
        def lens(which):
            return np.array([warm.long.unused.shape(words[k])[1] for k in which])
        a,b,c = map(lens,(near,inside,last))
        stats = around.tiny.together.counts(words,s)
        return [sum(a<=2),a.mean(),sum(b<=2),b.mean(),c.mean(),stats[5],stats[9],
                sum(words[k] in ("s","sy") for k in near),sum(words[k] in ("d","dy") for k in near)]
    return t,w,score


def rows(start,on):
    t,w,score = context()
    yield ["Book",0,*score(w)]
    def trial(pair):
        seed,rule = pair
        table = dict(t,on=on,moved=relocate(t,seed))
        words = warm.generate(table,seed,rule,w,node)
        return [rule,seed,*score(words)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(start+i*100,r) for i in range(16) for r in rules])


def save(data,name):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed tiny mean other avg last local pairs s d".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
    print(data[0])
    values = {r:np.array([row[2:] for row in data if row[0]==r]) for r in rules}
    for r,x in values.items():
        print(r,"mean",x.mean(0).round(4))
        print("distance",abs(x-data[0][2:]).mean(0).round(4))
        print("Little closer",(abs(values["Little"]-data[0][2:])<abs(x-data[0][2:])).sum(0))


if __name__ == "__main__":
    save(list(rows(603000,True)),"plant-visitor")
