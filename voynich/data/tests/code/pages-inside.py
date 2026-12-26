"""Compare the inside and outside with other sheets nearby.

    python tools/pages-inside.py sources/corpora
"""
from collections import Counter
import csv
import grid
import importlib
import itertools
import numpy as np

src=importlib.import_module("pages-faces")


def sample():
    meta,words=src.src.sample()
    profiles={p:{w:src.src.prob(len(ws),k) for w,k in Counter(ws).items()} for p,ws in words.items()}
    def together(p,q):
        return sum(v*profiles[q].get(w,0) for w,v in profiles[p].items())
    for key,g,ps,ws in src.sample():
        a,b,c,d=ps
        distance=meta[c][-1]-meta[b][-1]
        peers=[q for q in meta if q not in ps and meta[q][:-1]==meta[a][:-1]]
        def delta(f):
            return (f(b)+f(c)-f(a)-f(d))/2
        diversity=delta(lambda p:sum(profiles[p].values()))
        inside=together(b,c)
        outside=together(a,d)
        other=delta(lambda p:np.mean([together(p,q) for q in peers])) if peers else None
        yield key,distance,len(peers),inside,outside,diversity,other


def rows():
    data=list(sample())
    assert len(data)==27
    for key,dist,n,i,o,v,t in data:
        yield [key,dist,1,n,i,o,i-o,v,t if n else "-",i-o-t if n else "-"]+["-"]*4
    sets={"All":data,"Facing":[r for r in data if r[1]==1],
          "Apart":[r for r in data if r[1]!=1],"Peers":[r for r in data if r[2]],
          "No peers":[r for r in data if not r[2]]}
    for letter in sorted({r[0][0] for r in data}):
        sets["No "+letter]=[r for r in data if r[0][0]!=letter]
    rng=np.random.default_rng(477)
    for name,rs in sets.items():
        n=len(rs)
        i,o,v=np.mean([r[3:6] for r in rs],axis=0)
        d=np.array([r[3]-r[4] for r in rs])
        if all(r[2] for r in rs):
            t=np.mean([r[6] for r in rs])
            extra=d.mean()-t
        else:
            t=extra="-"
        signs=np.array(list(itertools.product((-1,1),repeat=n))) if n<=12 else rng.choice([-1,1],(50000,n))
        sims=(signs*d).mean(axis=1)
        yield [name,"-",n,"-",i,o,i-o,v,t,extra,sum(d>0),len(sims),
               sum(sims>=d.mean()-1e-9),sum(abs(sims)>=abs(d.mean())-1e-9)]


def main():
    with (grid.ROOT/"meaning/pages-inside.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sheet distance n peers inside outside diff words unrelated extra positive tries high either".split())
        values=list(rows())
        for r in values:
            out=[round(float(v),6) if isinstance(v,float) else v for v in r]
            w.writerow(out)
            if r[1]=="-":
                print(*out)
        print(len(values))


if __name__=="__main__":
    main()
