"""Give a writer a second choice before a drawing, without favoring any sign."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

around = importlib.import_module("plant-around")
warm = around.warm
tiny = around.tiny
node = tiny.size.node.replace("{Writer}", "{Writer,letters}").replace("{T, seed}", "{T, seed, rule}").replace("const lines=[];", """
const usual = w.inventWord;
w.inventWord = function(...args) {
  const [line,i] = args, first=usual.apply(this,args);
  if (rule==='Same' || !i || !line.gap.has(i+1)) return first;
  const state=this.state, spare=this.spare;
  this.state=(state ^ 0x415a63bf) >>> 0;
  try {
    const alt=usual.apply(this,args);
    const change=rule==='Coin' ? this.random()<.5 : letters(alt).length < letters(first).length;
    return change ? alt : first;
  } finally {
    this.state=state;
    this.spare=spare;
  }
};
const lines=[];
""")


def context():
    t,w,overall = tiny.context()
    gaps = around.check.marks(t,w)
    real = around.layouts(t,gaps,0)
    keys = [(p,l,i-1) for (p,l),bs in gaps.items() for i in bs if i>=2 and (p,l,i-1) in w]
    assert len(keys)==378
    def score(words):
        sizes = [warm.long.unused.shape(words[k])[1] for k in keys]
        return [sum(n<=2 for n in sizes),np.mean(sizes),
                *(sum(words[k] in (x,x+"y") for k in keys) for x in "sdr"),
                sum(words[k]=="sy" for k in keys),*overall(words)]
    return real,w,score


def rows(rules,seeds,code=node):
    t,w,score = context()
    yield ["Book",0,*score(w)]

    def one(pair):
        rule,seed = pair
        made = warm.generate(t,seed,rule,w,code)
        if rule=="Same" and seed==seeds[0]:
            assert made==warm.generate(t,seed,rule,w,tiny.size.node)
        return [rule,seed,*score(made)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(one,[(r,i) for i in seeds for r in rules])


def save(data,name,rules,focus):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed small length s d r sy tiny mean gap page sheet total pairs once common".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
    print(data[0])
    values = {r:np.array([row[2:] for row in data if row[0]==r]) for r in rules}
    for r,x in values.items():
        print(r,"mean",x.mean(0).round(4))
        print("distance",abs(x-data[0][2:]).mean(0).round(4))
        print(focus,"closer",(abs(values[focus]-data[0][2:])<abs(x-data[0][2:])).sum(0))


if __name__ == "__main__":
    rules = ["Same","Coin","Short"]
    save(list(rows(rules,range(592000,592016))),"plant-second",rules,"Short")
