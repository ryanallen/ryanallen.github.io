"""Try favoring words from the previous star page on this sheet or a different one."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

choice = importlib.import_module("star-choices")
even = choice.even
fake = even.draw.match.fake

code = """
import fs from 'node:fs';
import {Writer,letters} from './web/site/fake.js';
const {T,seed,rule} = JSON.parse(fs.readFileSync(0,'utf8'));
class Test extends Writer {
  moodWord(tab,A,style) {
    if (!this.prefer) return super.moodWord(tab,A,style);
    const p=this.p,T=this.T,c=[],wt=[];
    for (let i=0;i<p.n_tau;i++){
      const w=this.drawWord(tab,A,style);
      let v=Math.exp(this.mood*((-Math.log((T.words[w]||0)+1)-T.rare[0])/T.rare[1]));
      if(p.ff_beta>0 && A[0]==='<' && A.length>1)
        v*=Math.exp(p.ff_beta*(this.top.has(w)?1:-p.ff_gamma)*(T.pull[A.slice(1)+' '+letters(w)[0]]??-3));
      c.push(w);
      wt.push(this.prefer.get(w)===1 ? 4*v : v);
    }
    return this.pick(c,wt);
  }
}
const w=new Test(T,seed);
if(!(w.p.n_tau>1)) throw Error("no choice");
const previous=[],lines=[];
for (const [at,p] of T.pages.entries()){
  const same=previous.find(a=>a.sheet===p[1]), other=previous.find(a=>a.sheet!==p[1]);
  w.prefer=same && other && rule!=="Usual" ? (rule==="Same"?same:other).counts : null;
  const page=w.page(at).map(l=>l.ws), counts=new Map();
  for (const word of page.flat()) counts.set(word,(counts.get(word)||0)+1);
  previous.unshift({sheet:p[1],counts});
  if(at>=2) lines.push(...page);
}
process.stdout.write(JSON.stringify({lines}));
"""


def context(js=code):
    sheets,_ = fake.aside.setup()
    warm = fake.sites.other.around.warm
    t,w,starts = warm.long.layout()
    t,w,_ = warm.subset(t,"Stars",w,starts)
    _,_,source,_,_ = next(fake.sites.sources())
    def trial(job):
        method,seed = job
        values = warm.generate(t,seed,method,w,js) if seed else w
        return {p:[(l,i,[values[p,l,j] for j in range(i-1,i-1+len(a))]) for l,i,a in source[p]] for p in sheets}
    return sheets,trial


def report(pages,sheets):
    chosen = choice.compare(pages,sheets)
    words = {p:[w for _,_,a in pages[p] for w in a] for p in sorted(sheets)}
    scores = even.scores(words,200)
    inside = defaultdict(list)
    for g,x in scores.items():
        if len({sheets[p] for p in g})==1:
            inside[sheets[g[0]]].append(x)
    variety = [even.draw.match.expected(Counter(a),200) for a in words.values()]
    pairs = [(a,b) for p in words for _,_,line in pages[p] for a,b in zip(line,line[1:])]
    rate = 100*sum(a==b for a,b in pairs)/len(pairs)
    return [chosen[4],chosen[5],chosen[2],chosen[3],round(mean(mean(a) for a in inside.values()),7),
            round(max(variety),7),round(mean(variety),7),round(rate,7)]


def rows(js=code,base=692000,n=16):
    sheets,trial = context(js)
    def run(job):
        return [*job,*report(trial(job),sheets)]
    yield run(("Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,[(rule,base+100*j) for j in range(n) for rule in ("Usual","Same","Other")])


def save(data,name):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed sheet rich high lead average most variety doubles".split())
        wr.writerows(data)
    print(data[0])
    for i in range(1,4):
        subset = data[i::3]
        print(subset[0][0],[round(mean(r[j] for r in subset),5) for j in range(4,10)],
              [round(mean(abs(r[j]-data[0][j]) for r in subset),5) for j in range(4,10)],
              [sum(abs(r[j]-data[0][j])<abs(s[j]-data[0][j]) for r,s in zip(subset,data[1::3])) for j in range(4,10)])


if __name__=="__main__":
    save(list(rows()),"star-borrow")
