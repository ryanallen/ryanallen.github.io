"""Try a preference for a group of endings among first suggestions."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

family = importlib.import_module("star-family")
tall = family.tall
last = family.last
code = """
import fs from 'node:fs';
import {Writer,letters} from './web/site/fake.js';
const {T,seed,rule} = JSON.parse(fs.readFileSync(0,'utf8'));
class Test extends Writer {
  moodWord(tab,A,style) {
    const p=this.p,T=this.T,c=[],wt=[];
    for(let i=0;i<p.n_tau;i++){
      const w=this.drawWord(tab,A,style);
      let v=Math.exp(this.mood*((-Math.log((T.words[w]||0)+1)-T.rare[0])/T.rare[1]));
      if(p.ff_beta>0 && A[0]==='<' && A.length>1)
        v*=Math.exp(p.ff_beta*(this.top.has(w)?1:-p.ff_gamma)*(T.pull[A.slice(1)+' '+letters(w)[0]]??-3));
      const like=rule==='Tall'?/[ktpf]e+dy$/.test(w):rule==='All' && w.endsWith('dy');
      c.push(w);
      wt.push(like?1.5*v:v);
    }
    return this.pick(c,wt);
  }
}
const w=new Test(T,seed);
const lines=T.pages.map((p,i)=>w.page(i)).slice(2).flatMap(page=>page.map(l=>l.ws));
process.stdout.write(JSON.stringify({lines}));
"""
labels = tall.leaders+tall.categories


def scores(pages,sheets):
    values = family.report(pages,sheets)
    words = tall.stats(pages,sheets)[0]
    groups = [sum(n for w,n in words.items() if tall.family(w)==k) for k in labels]
    return [*values,*groups,sum(n for w,n in words.items() if w.endswith("dy")),words["chedy"]]


def rows(js=code,start=684000,n=16,rules=("Usual","Tall","All")):
    sheets,trial = last.borrow.context(js)
    target = scores(trial(("Book",0)),sheets)
    def run(job):
        vals = scores(trial(job),sheets)
        err = [abs(x-y) for x,y in zip(vals,target,strict=True)]
        return [*job,*vals,sum(err[11:17]),sum(err[13:17])]
    yield ["Book",0,*target,0,0]
    with ThreadPoolExecutor(2) as pool:
        yield from pool.map(run,[(r,start+100*j) for j in range(n) for r in rules])


def save(name,data):
    keys = "rule seed doubles types draw most near variety high average leaders rest outside long short qody qoy otherdy othery dy chedy error other".split()
    assert all(len(r)==len(keys) for r in data)
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow(keys)
        wr.writerows(data)
    print(len(data),keys,data[0])
    for rule in dict.fromkeys(r[0] for r in data[1:]):
        block = [r for r in data if r[0]==rule]
        print(rule,[round(mean(r[i] for r in block),4) for i in range(2,len(keys))])
        print("Error",[round(mean(abs(r[i]-data[0][i]) for r in block),4) for i in range(2,len(keys))])


if __name__=="__main__":
    data = list(rows())
    ref = {(int(r["seed"]),r["group"]):int(r["uses"]) for r in grid.read_tsv(grid.ROOT/"meaning/star-tall.tsv") if r["source"]=="Shared"}
    for r in data[1::3]:
        assert [ref[r[1],k] for k in labels]==r[13:19]
    save("star-first-choice",data)
