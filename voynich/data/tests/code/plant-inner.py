"""Try a smaller preference for short words away from the plant drawings."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

bank = importlib.import_module("plant-bank")
ends = bank.ends
rules = ["Usual","Short","Four"]
extra = """
  if (rule!=='Usual') {
    const old=w.inventWord, weights=T.lengths.mid, chosen={...weights};
    for (const size of rule==='Short'?[1,2]:[4]) chosen[size]*=1.5;
    w.inventWord=function(l,i,...args) {
      if (i===0 || i===l.n-1 || l.gap.has(i) || l.gap.has(i+1)) {
        return old.call(this,l,i,...args);
      }
      T.lengths.mid=chosen;
      try {
        return old.call(this,l,i,...args);
      } finally {
        T.lengths.mid=weights;
      }
    };
  }
"""
code = ends.code.replace("  lines.push",extra+"  lines.push")
assert code.count("T.lengths.mid=chosen")==1


def rows():
    t,w,score = ends.visitor.context()
    assert all(t["lengths"]["mid"][str(n)]>0 for n in (1,2,4))
    keys = [(p[0],l,i) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
            for n,_,_,g,l in ls for i in range(1,n-1)
            if i not in g and i+1 not in g and (p[0],l,i) in w]
    near = [k for page in bank.places(t,w).values() for _,k,g in page if g==1]
    vocab = set(w.values())
    def count(words,where):
        return bank.clips.inventory(words[k] for k in where)
    ref = count(w,keys)
    at = count(w,near)
    def trial(job):
        rule,seed = job
        words = ends.warm.generate(dict(t,on=False),seed,rule,w,code) if seed else w
        c = count(words,keys)
        s = score(words)
        return [rule,seed,len(keys),len(keys)-c["*"],sum((c-ref).values()),
                sum(n for u,n in c.items() if u!="*" and u not in vocab),
                np.mean([len(bank.clips.signs(words[k])) for k in keys]),
                s[0],sum((count(words,near)-at).values()),s[5],s[6]]
    yield trial(("Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(r,630000+100*j) for j in range(16) for r in rules])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-inner.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed spots tiny changes unseen mean near moves repeat pairs".split())
        for row in data:
            wr.writerow([round(float(v),6) if isinstance(v,(float,np.floating)) else v for v in row])
    print(data[0])
    groups = [np.array([row[3:] for row in data[1+i::3]]) for i in range(3)]
    for name,x in zip(rules,groups,strict=True):
        print(name,x.mean(0).round(6),np.sum(abs(groups[1]-data[0][3:])<abs(x-data[0][3:]),axis=0))
