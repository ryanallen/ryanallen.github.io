"""Give two spellings to a meaningless writer and move them for a control."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

lists = importlib.import_module("plant-lists")
ends = lists.ends


def rows():
    t,w,_ = ends.visitor.context()
    places = list(ends.places(t,w))
    def trial(seed):
        fake = ends.warm.generate(dict(t,on=False),seed,"Usual",w,ends.code)
        pts = [(p,t["pages"][p+2][1],g,fake[k],2) for p,g,k in places
               if ends.warm.long.unused.shape(fake[k])[1]==2]
        rng = random.Random(seed)
        near = [i for i,x in enumerate(pts) if x[2]==1]
        other = [i for i,x in enumerate(pts) if x[2]==0]
        chosen = [(i,rng.choice(["dy"]*13+["sy"]*8)) for i in near if rng.random()<21/51]
        assert len(other)>=len(chosen)
        edge,away = pts.copy(),pts.copy()
        same = 0
        waiting = []
        def put(rows,i,u):
            p,s,g,_,n = rows[i]
            rows[i] = p,s,g,u,n
        for i,u in chosen:
            put(edge,i,u)
            matches = [j for j in other if pts[j][0]==pts[i][0]]
            if matches:
                j = rng.choice(matches)
                other.remove(j)
                put(away,j,u)
                same += 1
            else:
                waiting.append(u)
        for j,u in zip(rng.sample(other,len(waiting)),waiting,strict=True):
            put(away,j,u)
        out = []
        for rule,words in (("Usual",pts),("Here",edge),("Away",away)):
            c = sum(words[i][3] in ("dy","sy") for i in near)
            a = list(lists.score(words,2,False,seed))
            b = list(lists.score(words,2,True,seed))
            out.append([rule,seed,len(near),len(chosen) if rule!="Usual" else 0,
                        same if rule=="Away" else 0,c,a[1][8],a[1][10],a[3][8],a[3][10],b[1][8]])
        return out
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,[626000+100*j for j in range(16)]):
            yield from batch


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-taught.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed tiny tries same pair gain high best better rest".split())
        wr.writerows(data)
    for i in range(3):
        x = np.array([r[2:] for r in data[i::3]])
        print(data[i][0],x.mean(0),sum(x[:,4]>=.0264245),sum(x[:,6]>=.0264245),
              sum(x[:,7]==0),sum((x[:,4]>=.0264245)&(x[:,7]==0)&(x[:,8]<0)))
