"""Give freshly drawn words a preference learned from earlier invented pages."""
from collections import Counter
import csv
import importlib
import re
from statistics import mean
import grid

ranks = importlib.import_module("plant-word-ranks")
edge = ranks.edge
code = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T,seed,rule}=JSON.parse(fs.readFileSync(0,'utf8'));
const [from,weight]=rule.split(' ').map(Number), counts=new Map();
class Trial extends Writer {
  newWord(tab,A,style) {
    this.picking=true;
    try { return super.newWord(tab,A,style); }
    finally { this.picking=false; }
  }
  like(w) {
    return super.like(w)*(this.picking && this.favorites.has(w) ? weight : 1);
  }
}
const w=new Trial(T,seed);
const lines=T.pages.map((p,i)=>{
  const use=p[3]==='1' && p[4]==='herbal';
  const order=[...counts.keys()].filter(k=>counts.get(k)>=2).sort((a,b)=>counts.get(b)-counts.get(a)||(a<b?-1:a>b?1:0));
  w.favorites=new Set(use?order.slice(from-1,from+10):[]);
  const page=w.page(i);
  if(use) for(const line of page) for(const v of line.ws) counts.set(v,(counts.get(v)||0)+1);
  return page;
}).slice(2).flatMap(page=>page.map(l=>l.ws));
process.stdout.write(JSON.stringify({lines}));
"""


def measure(pages):
    counts = Counter(v for ws in pages.values() for v in ws)
    values = sorted(counts.values(),reverse=True)
    n = sum(values)
    shares = [100*sum(values[a-1:b])/n for a,b in ranks.bands]
    repeats = sum(len(ws)-len(set(ws)) for ws in pages.values())
    doubles = sum(a==b for ws in pages.values() for a,b in zip(ws,ws[1:]))
    leaf = {p:re.search(r"\d+",p)[0] for p in pages}
    sets = {p:set(ws) for p,ws in pages.items()}
    shared = mean(100*len(s&t)/len(s|t) for p,s in sets.items() for q,t in sets.items()
                  if p<q and leaf[p]!=leaf[q])
    return [*shares,sum(v>=50 for v in values),len(values),100*repeats/n,
            100*doubles/(n-len(pages)),shared]


def run(code,rules,starts):
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    real = edge.words(w,labels)
    target = measure(real)
    def row(rule,seed,r):
        err = sum(abs(u-v) for u,v in zip(r[:5],target[:5]))
        return [rule,seed,*[round(a,6) for a in r],round(err,6)]
    yield row("Book",0,target)
    for seed in starts:
        for name,rule in rules:
            out = edge.warm.generate(t,seed,rule,w,code)
            if name=="Usual" and seed==starts[0]:
                assert out==edge.warm.generate(t,seed,"Usual",w,edge.made.code)
            pages = edge.words(out,labels)
            assert list(map(len,real.values()))==list(map(len,pages.values()))
            yield row(name,seed,measure(pages))


def save(name,data):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule trial one next seven eight rest common types repeat doubles shared error".split())
        wr.writerows(data)
    base = [r[-1] for r in data if r[0]=="Usual"]
    for k in dict.fromkeys(r[0] for r in data):
        sub = [r for r in data if r[0]==k]
        print(k,*[round(mean(col),3) for col in list(zip(*sub))[2:]],sum(r[-1]<v for r,v in zip(sub,base)))


if __name__=="__main__":
    rules = [("Usual","2 1"),("First half","2 1.5"),("First double","2 2"),
             ("Later half","13 1.5"),("Later double","13 2")]
    save("plant-own-favorites",list(run(code,rules,range(782000,782800,100))))
