"""Check whether a second short word needs the same help as the first."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

repeat = importlib.import_module("plant-repeat-size")
both = repeat.both
code = both.code.replace("rule==='Short'?", "rule!=='Four'?").replace(
    "T.lengths.mid=chosen;", """
      if (rule==='After' && letters(this.previous).length<=2) {
        return old.call(this,l,i,...args);
      }
      T.lengths.mid=chosen;""")
assert code.count("letters(this.previous)")==code.count("rule!=='Four'?")==1


def rows():
    t,w,score = both.ends.visitor.context()
    keys = [(p[0],l,i) for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
            for n,_,_,g,l in ls for i in range(1,n-1)
            if i not in g and i+1 not in g and (p[0],l,i) in w and (p[0],l,i-1) in w]
    def trial(job):
        rule,seed = job
        words = both.ends.warm.generate(dict(t,on=True),seed,rule,w,code) if seed else w
        size = {k:len(both.bank.clips.signs(u)) for k,u in words.items()}
        n = [0]*4
        prev = 0
        for p,l,i in keys:
            small = size[p,l,i-1]<=2
            prev += small
            j = size[p,l,i]
            if j in (1,2):
                n[(0 if small else 2)+j-1] += 1
        c = repeat.counts(words)
        return [rule,seed,len(keys),prev,sum(n),sum(n[:2]),sum(n[2:]),*n,c[0],c[-1],score(words)[0]]
    yield trial(("Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(r,653000+100*j) for j in range(16) for r in ("Usual","Short","After")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-after.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed places previous tiny short long sone stwo lone ltwo pairs both near".split())
        wr.writerows(data)
    print(data[0])
    for j in range(1,4):
        a = np.array([row[3:] for row in data[j::3]])
        print(data[j][0],a.mean(0),abs(a-data[0][3:]).mean(0))
