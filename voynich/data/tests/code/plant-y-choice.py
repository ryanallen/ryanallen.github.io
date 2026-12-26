"""Give each page or sheet a random preference for words ending in y."""
from collections import Counter,defaultdict
from statistics import mean,pstdev
import csv
import importlib
import numpy as np
import grid

home = importlib.import_module("plant-letter-home")
settings = importlib.import_module("plant-letter-settings")
edge = settings.edge
code = edge.made.code.replace("const w=new Writer(T,seed);", """
let state=(seed^0xd54ab012)>>>0;
function toss() {
  state=(Math.imul(1664525,state)+1013904223)>>>0;
  return state>=2147483648?1:-1;
}
const coins=new Map();
class Trial extends Writer {
  page(i) {
    const sheet=this.T.pages[i][1];
    if(!coins.has(sheet)) coins.set(sheet,toss());
    const a=coins.get(sheet), b=toss();
    this.factor=2**(rule==='Page'?b:rule==='Sheet'?a:rule==='Split'?(a+b)/2:0);
    return super.page(i);
  }
  like(word) {
    return super.like(word)*(this.once && word.endsWith('y')?this.factor:1);
  }
}
const w=new Trial(T,seed,{plantFavorites:true});""")
rules = ("Base","Sheet","Page","Split")


def stats(pages,names):
    sheets = defaultdict(list)
    vals = []
    for p,ws in pages.items():
        v = 100*sum(w.endswith("y") for w in ws)/len(ws)
        sheets[names[p]].append(v)
        vals.append(v)
    folds,sides = [],[]
    for vs in sheets.values():
        if len(vs)==4:
            a,b,c,d = vs
            folds.append(abs(a+b-c-d)/2)
            sides.extend((abs(a-b),abs(c-d)))
    assert len(folds)==16
    sub = {p:ws[-36:] for p,ws in pages.items() if len(sheets[names[p]])==4}
    scores = {r[0]:r[5] for r in home.score(sub,names)}
    return np.array([mean(vals),pstdev(vals),mean(folds),mean(sides),scores["Fold"],scores["Side"]])


def rows():
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    real = edge.words(w,labels)
    goal = stats(real,names)
    a,_,b = settings.measure(real,names,home.letters)
    def row(seed,rule,pages):
        y = stats(pages,names)
        s,_,c = settings.measure(pages,names,home.letters)
        err = abs(y-goal)
        return [seed,rule,*[round(z,6) for z in (*y,err[:4].mean(),err[4:].mean(),
                abs(s-a).mean(),abs(c[:5]-b[:5]).sum(),abs(c[6:]/b[6:]-1).sum())]]
    yield row(0,"Book",real)
    for seed in range(809000,809800,100):
        for rule in rules:
            out = edge.warm.generate(t,seed,rule,w,code)
            if seed==809000 and rule=="Base":
                assert out==edge.warm.generate(t,seed,"Both",w,settings.prior.code)
            yield row(seed,rule,edge.words(out,labels))


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-y-choice.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("trial rule rate spread fold sides across back error rare letters shares other".split())
        wr.writerows(data)
    print(*data[0])
    base = [r for r in data if r[1]=="Base"]
    for rule in rules:
        sub = [r for r in data if r[1]==rule]
        print(rule,*[round(mean(col),4) for col in list(zip(*sub))[2:]],
              *[sum(r[i]<u[i] for r,u in zip(sub,base)) for i in range(8,13)])
