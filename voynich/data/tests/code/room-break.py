"""Can spacing down the page predict which lines stop together?

    python tools/room-break.py sources/corpora
"""
import csv
import grid
import importlib
from collections import defaultdict
import numpy as np

step=importlib.import_module("room-step")
N=20000


def contrasts(x,h,index):
    _,f,d=step.score(x,h)
    return f[:,index],f[:,index]-f.mean(axis=1),(f.argmax(axis=1)==index).astype(float)


def data():
    rng=np.random.default_rng(382)
    for p,l,x,y in step.pages():
        gaps=np.diff(y)[2:9]
        i=int(gaps.argmax())
        yield p,l,i,y,x,{
            "Ink":x[None,:],
            "Shuffle":rng.permuted(np.tile(x,(N,1)),axis=1),
            "Flat":rng.normal(0,.6,(N,12)),
            "Slant":rng.normal(0,.6,(N,12))+3*(y-y.min())/np.ptp(y),
            "Step":rng.normal(0,.6,(N,12))+3*(np.arange(12)>=i+3)}


def main():
    groups=defaultdict(lambda:defaultdict(list))
    rows=[]
    for p,l,i,y,x,variants in data():
        for kind,v in variants.items():
            answer=contrasts(v,y,i)
            groups["Eleven"][kind].append(answer)
            if p not in ("f84r","f116r"):
                groups["Nine"][kind].append(answer)
            if kind=="Ink":
                j=int(step.score(v,y)[1][0].argmax())
                print(p,l[i+2],l[j+2])
                rows.append([p,kind,l[i+2],l[i+3],y[i+3]-y[i+2],l[j+2],*np.array(answer)[:,0],"-","-","-"])
    totals=[]
    for group,d in groups.items():
        target=np.mean(d["Ink"],axis=0)
        for kind,v in d.items():
            made=np.mean(v,axis=0)
            count=np.sum(made>=target-1e-10,axis=1)
            row=[group,kind,"-","-","-","-",*np.mean(made,axis=1),*(count if kind!="Ink" else ["-"]*3)]
            print(*[round(float(x),5) if isinstance(x,float) else x for x in row])
            totals.append(row)
    with (grid.ROOT/"meaning/room-break.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page kind above below gap best share gain agree ashigh asbig asmany".split())
        for r in totals+rows:
            w.writerow([round(float(v),5) if isinstance(v,float) else v for v in r])
    print(len(totals)+len(rows))


if __name__=="__main__":
    main()
