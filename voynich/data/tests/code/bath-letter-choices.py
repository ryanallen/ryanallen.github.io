"""Measure how much invented page preferences can move the bath comparisons."""
from statistics import mean
from collections import Counter
import csv
import importlib
import numpy as np
import grid

prior = importlib.import_module("bath-letter-home")
apart = prior.apart
edge = apart.edge
rules = ("Base","End","Letters")
code = edge.made.code.replace("const w=new Writer(T,seed);","""
let state=(seed^0x103820)>>>0;
function flip() {
  state=(Math.imul(state,1664525)+1013904223)>>>0;
  return state>=2147483648?1:-1;
}
class Trial extends Writer {
  page(i) {
    this.factors = new Map([..."acdehiklnoqrsty"].map(c=>[c,flip()]));
    this.use = this.T.pages[i][4]==='biological';
    return super.page(i);
  }
  newWord(tab,A,style) {
    if(!this.use) return super.newWord(tab,A,style);
    const c=[];
    for(let i=0;i<5;i++) c.push(this.moodWord(tab,A,style));
    return this.pick(c,c.map(w=>this.like(w)));
  }
  like(w) {
    let weight=super.like(w);
    if(!this.use) return weight;
    if(rule==='End' && w.endsWith('y')) weight*=2**this.factors.get('y');
    if(rule==='Letters') for(const c of new Set(w)) weight*=1.25**(this.factors.get(c)??0);
    return weight;
  }
}
const w=new Trial(T,seed);""")


def cases(section,starts):
    t,w,_ = edge.warm.long.layout()
    allowed = edge.made.sites.readings.texts_all.WORKING_PAGES
    assert all(p[0] in allowed for p in t["pages"])
    take = [i for i,p in enumerate(t["pages"]) if p[3]=="2" and p[4]==section]
    warmup = [i for i in range(len(t["pages"])) if i not in take][:2]
    small = dict(t,**{k:[t[k][i] for i in warmup+take] for k in ("pages","lines")})
    names = {p[0]:p[1] for p in small["pages"][2:]}
    assert len(names)==(20 if section=="herbal" else 16)
    assert set(Counter(names.values()).values())=={4}
    raw = {k:v for k,v in w.items() if k[0] in names}
    for seed in starts:
        for rule in rules:
            words = edge.warm.generate(small,seed,rule,raw,code)
            yield rule,seed,edge.words(words,names),names


def summary(pages,names):
    keep = {p:ws[-144:] for p,ws in pages.items()}
    assert all(len(ws)==144 for ws in keep.values())
    parts = [{p:ws[i:i+36] for p,ws in keep.items()} for i in range(0,144,36)]
    scores = []
    for outside in (False,True):
        draws = []
        for i,sub in enumerate(parts):
            bg = sub if not outside else {p:[w for j,d in enumerate(parts) if j!=i for w in d[p]] for p in sub}
            result = dict(prior.sheets(sub,names,bg))
            assert len(result)==4
            draws.append(mean(r[0] for r in result.values()))
        scores.append(mean(draws))
    rates = np.array([[100*sum(c in w for w in ws)/144 for c in apart.letters] for ws in keep.values()])
    length = mean(len(w) for ws in keep.values() for w in ws)
    repeats = mean(144-len(set(ws)) for ws in keep.values())
    return np.array([*scores,length,repeats]),rates.mean(axis=0),rates.std(axis=0)


def rows():
    goals = {src:summary(pages,names) for src,_,pages,names in prior.prior.cases("biological",[])}
    for rule,seed,pages,names in cases("biological",range(830000,831200,100)):
        x,r,s = summary(pages,names)
        for src,(a,b,c) in goals.items():
            yield [src,seed,rule,*[round(v,6) for v in (*x,*a,abs(r-b).mean(),abs(s-c).mean())]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/bath-letter-choices.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial rule inside outside length repeats book other size again rate spread".split())
        wr.writerows(data)
    for src in ("ZL","IT","RF"):
        for rule in rules:
            sub = [r for r in data if r[0]==src and r[2]==rule]
            print(src,rule,*[round(mean(col),3) for col in list(zip(*sub))[3:]],
                  *[sum(r[i]>=r[i+4] for r in sub) for i in (3,4)])
