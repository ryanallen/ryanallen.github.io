"""Check preferences learned on earlier pages of an invented book."""
from collections import Counter
import csv
import importlib
from statistics import mean
import grid

prior = importlib.import_module("plant-own-favorites")
edge = prior.edge
code = prior.code.replace(
    "const [from,weight]=rule.split(' ').map(Number), counts=new Map();",
    """const counts=new Map(), weight=rule==='Usual'?1:1.5;
let state=(seed^0x8ab37d1)>>>0;
function draw(n) {
  state=(Math.imul(state,1664525)+1013904223)>>>0;
  return Math.floor(state*n/4294967296);
}""").replace("newWord(tab,A,style) {","""remember(ws) {
    this.before=ws.at(-1);
    return super.remember(ws);
  }
  newWord(tab,A,style) {""").replace(
    "this.favorites.has(w) ?", "this.favorites.has(w) && (rule!=='Skip' || w!==this.before) ?").replace(
    "w.favorites=new Set(use?order.slice(from-1,from+10):[]);",
    """const ranks=Array.from({length:22},(_,j)=>j+1);
  if(rule==='Random') for(let j=21;j>0;--j) {
    const k=draw(j+1);
    [ranks[j],ranks[k]]=[ranks[k],ranks[j]];
  }
  w.favorites=new Set(use?ranks.slice(0,11).map(k=>order[k]).filter(Boolean):[]);""")


def transfer(pages,names):
    sheets = list(dict.fromkeys(names[p] for p in pages))
    assert len(sheets)==20
    first,second = [Counter(w for p,ws in pages.items() if names[p] in group for w in ws)
                    for group in (sheets[:10],sheets[10:])]
    def top(c):
        return set(sorted(c,key=lambda w:(-c[w],w))[:12])
    return len(top(first)&top(second)),100*sum(second[w] for w in top(first))/sum(second.values())


def rows():
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    real = edge.words(w,labels)
    target = prior.measure(real)
    def row(rule,seed,pages):
        r = prior.measure(pages)
        err = sum(abs(u-v) for u,v in zip(r[:5],target[:5]))
        return [rule,seed,*[round(a,6) for a in [*r,err,*transfer(pages,names)]]]
    yield row("Book",0,real)
    for seed in range(783000,784600,100):
        for rule in ("Usual","Early","Skip","Random"):
            out = edge.warm.generate(t,seed,rule,w,code)
            if seed==783000 and rule in ("Early","Usual"):
                assert out==edge.warm.generate(t,seed,"2 1.5" if rule=="Early" else "2 1",w,prior.code)
            pages = edge.words(out,labels)
            assert list(map(len,real.values()))==list(map(len,pages.values()))
            yield row(rule,seed,pages)


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-favorite-check.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule trial one next seven eight rest common types repeat doubles shared error held coverage".split())
        wr.writerows(data)
    base = [r for r in data if r[0]=="Usual"]
    print(*data[0])
    for k in ("Usual","Early","Skip","Random"):
        sub = [r for r in data if r[0]==k]
        print(k,*[round(mean(col),3) for col in list(zip(*sub))[2:]])
        print("closer",*[sum(abs(r[i]-data[0][i])<abs(u[i]-data[0][i]) for r,u in zip(sub,base))
                         for i in range(7,15)])
