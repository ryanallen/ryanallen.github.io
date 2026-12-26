"""Compare independent practice pages with continuous runs of the nonsense writer."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

mixed = importlib.import_module("plant-shuffled")
direction = mixed.clear.direction
continuous = direction.code.split("for (let at=",1)[0]+"""
const w=new Writer(T,seed+2,{});
w.below(T.pages.length-2);
w.page(0);
w.page(1);
w.p.tinyGap=true;
w.p.pictureList=true;
w.p.earlierPairs=rule==='Past';
if (rule==='Forget') w.p.recall=0;
for (let at=2;at<T.pages.length;at++) {
  lines.push(...w.page(at).map(l=>l.ws));
}
process.stdout.write(JSON.stringify({lines}));
"""


def rows():
    t,w,count = direction.ends.visitor.context()
    _,score = mixed.measure(t,w)
    def trial(job):
        rule,seed = job
        node = direction.code if rule=="Restart" else continuous
        words = direction.ends.warm.generate(dict(t,on=False),seed,rule,w,node) if seed else w
        row = score(rule,seed,words)
        c = count(words)
        return [*row[:2],*row[6:],c[6],c[0],c[2]]
    ref = trial(("Book",0))
    assert ref[8]==3.003003
    yield ref
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(r,648000+100*j) for j in range(16)
                                   for r in ("Restart","Forget","Keep","Past")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-memory.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed blocks sheets choices unequal wins losses gain repeat near inside".split())
        wr.writerows(data)
    print(data[0])
    for j in range(1,5):
        x = np.array([r[8:] for r in data[j::4]])
        print(data[j][0],x.mean(0).round(5),abs(x-data[0][8:]).mean(0).round(5),
              max(x[:,0]),sum(x[:,0]>=data[0][8]))
