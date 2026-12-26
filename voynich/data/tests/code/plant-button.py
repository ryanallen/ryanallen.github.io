"""Test previous-page words with the two practice pages behind the button."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

both = importlib.import_module("plant-both")
other = both.other
rules = ["Page","Local","Sheet"]
node = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T,seed,rule} = JSON.parse(fs.readFileSync(0,'utf8'));
const lines=[];
for(let i=2;i<T.pages.length;i++) {
  const w=new Writer(T,seed+i,{longStart:true,secondTurn:true});
  w.below(T.pages.length-2);
  const history=[];
  for(const j of [i-2,i-1]){
    const made=w.page(j);
    history.unshift({sheet:T.pages[j][1],words:made.flatMap(l=>l.ws)});
  }
  w.p.earlierPairs=true;
  const same=history.find(p=>p.sheet===T.pages[i][1]);
  if(rule!=='Page' && same) {
    const prior=new Map();
    if(rule==='Sheet') for(const word of same.words)
      prior.set(word,(prior.get(word)||0)+1);
    w.newWord=function(...args){
      const c=[];
      for(let j=0;j<5;j++) c.push(this.moodWord(...args));
      return this.pick(c,c.map(word=>{
        const weight=word===this.previous ? 1 : prior.get(word)===1 ? 4 : this.once.get(word)===1 ? 2 : 1;
        return this.like(word)*weight;
      }));
    };
  }
  lines.push(...w.page(i).map(l=>l.ws));
}
process.stdout.write(JSON.stringify({lines}));
"""


def score(words,starts):
    by = defaultdict(list)
    sizes = []
    for k,w in words.items():
        by[k[0]].append(w)
        if k not in starts:
            sizes.append(other.long.unused.shape(w)[1])
    m = other.together.counts(words,starts)
    return [len(by), np.mean([.4*both.prior.run.ten.forty.reuse(ws,40) for ws in by.values()]),
            m[5],m[9],m[3],np.mean(sizes),
            100*sum(n for _,n in Counter(words.values()).most_common(10))/len(words)]


def rows():
    t,w,s = other.long.layout()
    t,w,s = other.warm.subset(t,"Plants",w,s)
    pages = t["pages"]
    few = {p[0] for i,p in enumerate(pages) if i>=2 and any(x[1]==p[1] for x in pages[i-2:i])}
    assert len(few)==48

    def split(out,rule,seed):
        return [["All",rule,seed,*score(out,s)],["Same",rule,seed,
                *score({k:v for k,v in out.items() if k[0] in few},{k for k in s if k[0] in few})]]

    yield from split(w,"Book","-")

    def trial(seed):
        data = []
        for rule in rules:
            out = other.warm.generate(t,seed,rule,w,node)
            if rule=="Page":
                baseline = out
            else:
                assert all(v==baseline[k] for k,v in out.items() if k[0] not in few)
            data.extend(split(out,rule,seed))
        return data

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,[574000+i*100 for i in range(16)]):
            yield from batch


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-button.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("part rule seed pages total local pairs once length common".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for j,part in enumerate(["All","Same"]):
        print(data[j])
        v = {rule:np.array([r[4:] for r in data if r[:2]==[part,rule]]) for rule in rules}
        for rule,x in v.items():
            print(rule,np.median(x,0).round(5))
            print("Sheet closer",(abs(v["Sheet"]-data[j][4:]) < abs(x-data[j][4:])).sum(0))
