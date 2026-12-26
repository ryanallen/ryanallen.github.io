"""Count the tall-letter endings offered and kept by each step in the writer."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import json
import subprocess

import grid

tall = importlib.import_module("star-tall")
fake = tall.fake
groups = tall.leaders+tall.categories
code = """
import fs from 'node:fs';
import {Writer} from './web/site/fake.js';
const {T,seed,allowed}=JSON.parse(fs.readFileSync(0,'utf8'));
const result={};
function stage(step,w){
  const r=result[step]??={};
  let key=w;
  if(w!=='qokeedy' && w!=='qokeey'){
    key=/[ktpf]e+(dy|y)$/.test(w) ? (w.startsWith('qo')?'qo':'other')+(w.endsWith('dy')?' dy':' y') : 'outside';
  }
  r[key]=(r[key]||0)+1;
}
class Count extends Writer {
  remember(ws){
    this.record=this.allow?.[this.row]?.includes(ws.length);
    const w=super.remember(ws);
    if(this.record && w!==null) stage('Remember',w);
    return w;
  }
}
for(const [key,name] of Object.entries({drawWord:'Draw',moodWord:'Mood',newWord:'New',inventWord:'Invent',copyWord:'Copy'})){
  Count.prototype[key]=function(...args){
    const w=Writer.prototype[key].apply(this,args);
    if(this.record) stage(name,w);
    return w;
  }
}
const writer=new Count(T,seed);
for(const [i,list] of T.lines.entries()){
  writer.allow=list.map(row=>allowed[row[4]]||[]);
  const lines=writer.page(i);
  for(const [j,line] of lines.entries()){
    for(const k of writer.allow[j]) stage('Final',line.ws[k]);
  }
}
process.stdout.write(JSON.stringify(result));
"""


def rows():
    sheets,_ = fake.aside.setup()
    warm = fake.sites.other.around.warm
    t,w,starts = warm.long.layout()
    t,_,_ = warm.subset(t,"Stars",w,starts)
    _,_,pages,_,_ = next(fake.sites.sources())
    allowed = {}
    book = Counter()
    for p in sheets:
        for l,i,a in pages[p]:
            allowed.setdefault(l,[]).extend(range(i-1,i-1+len(a)))
            book.update(tall.family(w) or "outside" for w in a)
    ref = {(int(r["seed"]),r["group"]):int(r["uses"]) for r in grid.read_tsv(grid.ROOT/"meaning/star-tall.tsv")
           if r["source"]=="Shared" or (r["source"]=="ZL" and r["spaces"]=="Closed")}
    def report(seed,label,counts):
        n = sum(counts.values())
        if label in ("Book","Final"):
            assert n==sum(book.values())
            assert all(ref[seed,k]==counts.get(k,0) for k in groups)
        return [[seed,label,g,n,counts.get(g,0),round(1000*counts.get(g,0)/n,6) if n else -1] for g in groups]
    yield from report(0,"Book",book)
    def run(seed):
        payload = json.dumps(dict(T=t,seed=seed,allowed=allowed))
        proc = subprocess.run(["node","--no-warnings","--input-type=module","-e",code],cwd=grid.ROOT,
                              text=True,encoding="utf8",input=payload,stdout=subprocess.PIPE,check=True)
        stats = json.loads(proc.stdout)
        assert sum(sum(stats.get(k,{}).values()) for k in ("Invent","Copy","Remember"))==sum(book.values())
        return [r for k in ("Draw","Mood","New","Invent","Copy","Remember","Final")
                for r in report(seed,k,stats.get(k,{}))]
    with ThreadPoolExecutor(2) as pool:
        for block in pool.map(run,range(684000,685600,100)):
            yield from block


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-stages.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("seed stage group total uses rate".split())
        wr.writerows(data)
    print(len(data),groups)
    for label in dict.fromkeys(r[1] for r in data):
        counts = [sum(r[4] for r in data if r[1:3]==[label,k]) for k in groups]
        total = sum(r[3] for r in data if r[1:3]==[label,groups[0]])
        print(label,total,[round(n*1000/total,3) for n in counts] if total else "-")
