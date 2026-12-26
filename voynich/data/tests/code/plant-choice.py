"""Let an extra short spelling change what the fake writer does next."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

bank = importlib.import_module("plant-bank")
ends = bank.ends
extra = """
  if (rule==='List') {
    const old=w.pictureWord;
    w.pictureWord=function(l,...args) {
      const u=old.call(this,l,...args);
      const choices=T.shortList[l.sheet];
      if (!choices || letters(u).length<=2) return u;
      const state=this.state;
      this.state=(state ^ 0x203a51ef) >>> 0;
      try {
        return this.random()<1/16 ? this.pick(...choices) : u;
      } finally {
        this.state=state;
      }
    };
  }
"""
code = ends.code.replace("  lines.push",extra+"  lines.push")
assert code.count("const choices=")==1


def rows():
    t,w,score = ends.visitor.context()
    by = bank.places(t,w)
    t["shortList"] = bank.train(by,w,1)
    near = [k for page in by.values() for _,k,g in page if g==1]
    assert len(near)==378
    ref = bank.clips.inventory(w[k] for k in near)
    vocab = set(w.values())
    def trial(job):
        on,rule,seed = job
        words = ends.warm.generate(dict(t,on=on),seed,rule,w,code) if seed else w
        c = bank.clips.inventory(words[k] for k in near)
        a,b = ref.copy(),c.copy()
        for z in [a,b]:
            z["*"] += z.pop("dy",0)+z.pop("sy",0)
        stats = score(words)
        assert stats[0]==378-c["*"]
        return [int(on),rule,seed,sum((c-ref).values()),sum((b-a).values()),c["dy"],c["sy"],
                sum(n for u,n in c.items() if u!="*" and u not in vocab),*stats[:7]]
    yield trial((False,"Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(on,r,628000+100*j) for j in range(16)
                                   for on in (False,True) for r in ("Usual","List")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-choice.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("extra rule seed all rest dy sy unseen tiny length short inner last repeat pairs".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,(float,np.floating)) else v for v in row])
    print(data[0])
    for j in (1,3):
        a,b = (np.array([r[3:] for r in data[i::4]]) for i in (j,j+1))
        print(j,a.mean(0).round(5),b.mean(0).round(5),np.sum(b<a,axis=0))
