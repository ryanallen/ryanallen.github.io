"""Check the previous-word weight in the visitor's single-page mode."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

last = importlib.import_module("star-one-back")
code = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T,seed,rule} = JSON.parse(fs.readFileSync(0,'utf8'));
const options={longStart:false,secondTurn:false,room:0};
const pages=T.pages, lines=[];
for(let index=2;index<pages.length;index++){
  const probe=Object.create(Writer.prototype);
  function find(start){
    for(let n=start;n<start+100;n++){
      probe.state=n>>>0;
      if(2+probe.below(pages.length-2)===index) return n;
    }
  }
  const n=find(seed)??find(711400+(seed-709000)*pages.length+100*index);
  if(n===undefined) throw Error('missing layout '+index+' at '+seed);
  const w=new Writer(T,n,options);
  if(2+w.below(pages.length-2)!==index) throw Error('page choice differs');
  w.page(index-2);
  w.page(index-1);
  w.p.earlierPairs=w.p.tinyGap=w.p.pictureList=w.p.shortInside=false;
  w.p.adj_boost*=Number(rule);
  lines.push(...w.page(index).map(l=>l.ws));
}
process.stdout.write(JSON.stringify({lines}));
"""


def rows(start=709000,n=24,js=code):
    sheets,trial = last.borrow.context(js)
    def run(job):
        pages = trial(job)
        hits = Counter(x for p in sheets for _,_,a in pages[p] for x,y in zip(a,a[1:]) if x==y)
        return [*job,*last.score(pages,sheets),hits["qokeey"],hits["qokeedy"],hits["qokeey"]+hits["qokeedy"]]
    yield run((0,0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,[(rule,start+100*j) for j in range(n) for rule in (1,2)])


def save(data,name):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("weight seed doubles types draw most near variety high average one two both".split())
        wr.writerows(data)
    print(data[0])
    print("Smallest",min(r[2] for r in data[1:]))
    for i in range(2,13):
        ready = [(x[i],y[i]) for x,y in zip(data[1::2],data[2::2],strict=True) if min(x[i],y[i])>=0]
        target = data[0][i]
        print(i,len(ready),*[round(mean(fn(a[j]) for a in ready),5)
                              for fn in [lambda v:v,lambda v:abs(v-target)] for j in (0,1)],
              sum(abs(y-target)<abs(x-target) for x,y in ready),sum(abs(y-target)>abs(x-target) for x,y in ready))


if __name__=="__main__":
    save(list(rows()),"star-visitor")
