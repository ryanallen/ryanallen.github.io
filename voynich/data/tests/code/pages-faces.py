"""Compare the two faces of a folded sheet.

    python tools/pages-faces.py sources/corpora
"""
from collections import Counter
import csv
import grid
import importlib
import itertools
import numpy as np

src=importlib.import_module("pages-apart")
N=500


def sample():
    meta,words=src.sample()
    for r in grid.read_tsv(grid.ROOT/"pages/sheets.tsv"):
        p=r["pages"].split(";")
        if r["foldout"] or len(p)!=4 or not all(k in meta for k in p):
            continue
        if len(set(meta[k][:-1] for k in p))!=1:
            continue
        a,b=map(int,r["leaves"].split(";"))
        assert a<b and p==[f"f{n}{s}" for n in (a,b) for s in "rv"]
        yield r["sheet"],meta[p[0]][2],p,[words[k] for k in p]


def measure(data,rng):
    lengths=list(map(len,data))
    types=Counter(w for line in data for w in line)
    choices=np.array(list(types.values()))/sum(lengths)
    prob=[np.array([src.prob(n,k) for k in range(n+1)]) for n in lengths]
    real=[p[[c[w] for w in types]][None,:] for p,c in zip(prob,map(Counter,data))]
    def values(p):
        return np.stack([(p[i]*p[j]).sum(axis=1) for i,j in [(0,3),(1,2),(0,2),(1,3)]],axis=1)
    yield values(real)
    for separate in (False,True):
        piles=rng.multinomial(1500,choices,size=(2 if separate else 1,N))/1500
        fake=[p[rng.multinomial(n,piles[int(separate and i in (1,2))])]
              for i,(n,p) in enumerate(zip(lengths,prob))]
        yield values(fake)

def rows():
    data=list(sample())
    assert len(data)==27
    rng=np.random.default_rng(221)
    real,sheet,face=[np.stack(cases) for cases in zip(*(measure(ws,rng) for _,_,_,ws in data))]
    def effect(v):
        return v[...,:2].mean(axis=-1)-v[...,2:].mean(axis=-1)
    for (id,group,ps,ws),v in zip(data,real[:,0,:]):
        yield [id,group," ".join(ps),1,*v,effect(v)]+["-"]*5
    for tag in ("All","No A2","H","B","S"):
        ix=[j for j,(id,g,p,w) in enumerate(data) if tag in ("All",g) or (tag=="No A2" and id!="A2")]
        n=len(ix)
        d=effect(real[ix,0])
        obs=d.mean()
        flips=np.array(list(itertools.product([-1,1],repeat=n))) if n<15 else rng.choice([-1,1],(50000,n))
        sims=(flips*d).mean(axis=1)
        for name,v,dist in [("Trade",real,sims),("One pile",sheet,effect(sheet[ix]).mean(axis=0)),
                            ("Two piles",face,effect(face[ix]).mean(axis=0))]:
            yield [name,tag,"-",n,*v[ix].mean(axis=(0,1)),effect(v[ix]).mean(),
                   *np.quantile(dist,[.025,.975]),len(dist),sum(dist>=obs-1e-10),
                   sum(abs(dist)>=abs(obs)-1e-10)]


def main():
    with (grid.ROOT/"meaning/pages-faces.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("case group pages sheets outer inner fronts backs excess low high tries above either".split())
        for row in rows():
            out=[round(float(v),6) if isinstance(v,float) else v for v in row]
            w.writerow(out)
            if row[2]=="-" or row[0]=="A2":
                print(*out)


if __name__=="__main__":
    main()
