"""Let the writer favor a word it used once on another page."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import numpy as np

import grid

pile = importlib.import_module("plant-pile")
run = pile.run
other = run.other
rules = ["Page", "None", "Sheet", "Elsewhere"]
node = run.node.replace("const lines=[];", """
const lines=[], history=[];
let prior = new Map();
const draw = w.newWord;
w.newWord = function(...args) {
  if(rule==='Page') return draw.apply(this,args);
  const original = this.once;
  this.once = prior;
  try { return draw.apply(this,args); }
  finally {this.once = original;}
};
""").replace("  const got=w.page(i);", """
  const sheet=T.pages[i][1];
  const same=history.find(p=>p.sheet===sheet);
  const away=history.find(p=>p.sheet!==sheet);
  prior=new Map();
  if(same && away && (rule==='Sheet' || rule==='Elsewhere')){
    for(const word of (rule==='Sheet'?same:away).words)
      prior.set(word,(prior.get(word)||0)+1);
  }
  const got=w.page(i);
  history.unshift({sheet,words:got.flatMap(l=>l.ws)});
""")


def assess(words, pages, starts):
    a,b,_,c,d,_,e,f,*_ = pile.score(words, pages)
    m = other.together.counts(words, starts)
    lengths = [other.long.unused.shape(w)[1] for key,w in words.items() if key not in starts]
    common = run.ten.measure(words, pages)
    return [a-c, b-d, (a+b-c-d)/2, c-e, d-f, (c+d-e-f)/2,
            (a+b)/2, m[5], m[9], np.mean(lengths), 1.25*(common[0]+common[3])]


def rows():
    tables, real, starts = other.long.layout()
    t, w, s = other.warm.subset(tables, "Plants", real, starts)
    pages = [(p[0],p[1]) for p in t["pages"][2:]]
    yield ["Book","-",*assess(w, pages, s)]

    def trial(pair):
        seed, rule = pair
        out = other.warm.generate(t, seed, rule, w, node)
        if seed == 565000 and rule == "Page":
            assert out == other.warm.generate(t, seed, "Shared", w, run.node)
        return [rule, seed, *assess(out, pages, s)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial, [(565000+i, rule) for i in range(16) for rule in rules])


def save(data, name, rules, target):
    with (grid.ROOT / ("meaning/"+name+".tsv")).open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed first last page early late sheet total local pairs length common".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print(data[0])
    v = {rule: np.array([r[2:] for r in data if r[0]==rule]) for rule in rules}
    for rule in rules:
        print(rule, np.median(v[rule],axis=0).round(4))
        if rule != target:
            print(target,"closer", (abs(v[target]-data[0][2:]) < abs(v[rule]-data[0][2:])).sum(0))


if __name__ == "__main__":
    save(list(rows()), "plant-prior", rules, "Sheet")
