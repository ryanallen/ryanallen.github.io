"""Test preferences for earlier favorites that are already on this page."""
from collections import Counter
import csv
import importlib
from statistics import mean
import grid

check = importlib.import_module("plant-favorite-check")
prior = check.prior
edge = prior.edge
# Request the page tally but replace the usual second-use preference entirely.
code = check.code[:check.code.index("class Trial")] + """
class Trial extends Writer {
  newWord(tab,A,style) {
    if (!this.once) return super.newWord(tab,A,style);
    const c=[];
    for(let i=0;i<5;i++) c.push(this.moodWord(tab,A,style));
    return this.pick(c,c.map(w=>{
      let v=1;
      if(this.favorites.has(w) && w!==this.previous) {
        if(rule==='All') v=1.5;
        if(rule==='Here') v=this.once.has(w)?2:1;
        if(rule==='Both') v=this.once.has(w)?2:1.25;
      }
      return this.like(w)*v;
    }));
  }
}
const w=new Trial(T,seed,{secondTurn:true});
""" + check.code[check.code.index("const lines=T.pages"):]


def measure(pages,names):
    counts = Counter(w for ws in pages.values() for w in ws)
    singles = sum(v==1 for v in counts.values())
    pairs = sum(len(ws)-1-len(set(zip(ws,ws[1:]))) for ws in pages.values())
    return [*prior.measure(pages),singles,pairs,*check.transfer(pages,names)]


def rows(script,rules,starts):
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    real = edge.words(w,labels)
    target = measure(real,names)
    def row(rule,seed,pages):
        r = measure(pages,names)
        err = sum(abs(u-v) for u,v in zip(r[:5],target[:5]))
        other = sum(abs(r[i]/target[i]-1) for i in range(6,12))
        return [rule,seed,*[round(a,6) for a in [*r,err,other]]]
    yield row("Book",0,real)
    for seed in starts:
        for rule in rules:
            out = edge.warm.generate(t,seed,rule,w,script)
            if seed==starts[0] and rule=="Usual":
                assert out==edge.warm.generate(t,seed,"Usual",w,edge.made.code)
            pages = edge.words(out,labels)
            assert list(map(len,real.values()))==list(map(len,pages.values()))
            yield row(rule,seed,pages)


def save(name,data):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule trial one next seven eight rest common types repeat doubles shared singles pairs held coverage error other".split())
        wr.writerows(data)
    usual = [r for r in data if r[0]=="Usual"]
    print(*data[0])
    for k in dict.fromkeys(r[0] for r in data[1:]):
        sub = [r for r in data if r[0]==k]
        print(k,*[round(mean(col),3) for col in list(zip(*sub))[2:]])
        print("closer",*[sum(abs(r[i]-data[0][i])<abs(u[i]-data[0][i]) for r,u in zip(sub,usual))
                         for i in range(7,18)])


if __name__=="__main__":
    save("plant-favorites-here",list(rows(code,("Usual","All","Here","Both"),range(787000,787800,100))))
