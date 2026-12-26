"""Compare extra tries with ordinary and line-final spellings at plant gaps."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

clips = importlib.import_module("plant-clips")
ends = clips.ends
rules = ["Usual","Second","Third","ThirdEnd"]
extra = """
  if (rule!=='Usual') w.pictureWord=function(l,i,...rest) {
    const first=this.inventWord(l,i,...rest);
    if (letters(first).length<=2) return first;
    const state=this.state, spare=this.spare;
    const edge={...l,n:i+1};
    try {
      this.state=(state ^ 0x415a63bf) >>> 0;
      const next=this.inventWord(rule==='Second'?edge:l,i,...rest);
      if (letters(next).length<=2) return next;
      if (rule==='Second') return first;
      this.state=(state ^ 0x695cb057) >>> 0;
      this.spare=spare;
      const third=this.inventWord(rule==='ThirdEnd'?edge:l,i,...rest);
      return letters(third).length<=2 ? third : first;
    } finally {
      this.state=state;
      this.spare=spare;
    }
  };
"""
code = ends.code.replace("  lines.push",extra+"  lines.push")
assert code.count("const edge=")==1


def rows():
    t,w,score = ends.visitor.context()
    near = [(p[0],l,i-1) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
            for _,_,_,g,l in ls for i in g if i>1 and (p[0],l,i-1) in w]
    assert len(near)==378
    ref = clips.inventory(w[k] for k in near)
    vocab = set(w.values())
    def trial(item):
        rule,seed = item
        words = ends.warm.generate(dict(t,on=False),seed,rule,w,code) if seed else w
        c = clips.inventory(words[k] for k in near)
        s = score(words)
        assert s[0]==len(near)-c["*"]
        return [rule,seed,sum((c-ref).values()),sum(n for q,n in c.items() if q!="*" and q not in vocab),
                c["dy"],c["sy"],*s[:7]]
    yield trial(("Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(r,621000+j*100) for j in range(16) for r in rules])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-final.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed moves unseen dy sy tiny length away middle last nearpair farpair".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,(float,np.floating)) else v for v in row])
    print(data[0])
    groups = [np.array([row[2:] for row in data[1+i::len(rules)]]) for i in range(len(rules))]
    for rule,x in zip(rules,groups,strict=True):
        print(rule,x.mean(0).round(4),"wins against each",*[sum(x[:,0]<y[:,0]) for y in groups])
