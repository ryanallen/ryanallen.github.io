"""Count a pair of lines only once and compare width limits.

    python tools/stack-once.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

span=importlib.import_module("stack-span")
limits=np.arange(4,13)/4


def books():
    yield from span.original(named=True)
    for name,page in span.invented():
        if name in ("German","Random letters","Copy from above"):
            yield name,page,None


def pairs(name,page,loc):
    counts=np.zeros((len(limits),2,4),dtype=int)
    records=[]
    for i,v in enumerate(page):
        if v is None:
            continue
        for j in range(max(0,i-5),i):
            u=page[j]
            if u is None or abs(u[0]-v[0])>3:
                continue
            delta=abs(u[0]-v[0])
            n=0
            hits=[]
            for w,f,x,y in u[1]:
                if f:
                    continue
                for z,s,a,b in v[1]:
                    if s or y>=b:
                        continue
                    n+=1
                    if w==z:
                        hits.append(" ".join(w))
            if not n:
                continue
            counts[delta<=limits,int(i-j>1)]+=[n,len(hits),1,int(bool(hits))]
            if hits and name=="Voynich A":
                records.append([loc[j],loc[i],i-j,round(delta,5),len(hits)," / ".join(hits)])
    return counts,records


def main():
    corpus=defaultdict(list)
    pairs_a=[]
    for name,page,loc in books():
        counts,detail=pairs(name,page,loc)
        corpus[name].append(counts)
        for v in detail:
            pairs_a.append(v+["Yes" if counts[0,1,0] else "No",
                              "Yes" if all(counts[0,:,0]) else "No",
                              next((l for l,c in zip(limits,counts) if c[1,0]),"None")])
    rows=[]
    for label,pages in corpus.items():
        data=np.array(pages)
        for group,mask in [("Any",np.ones(len(data),dtype=bool)),("Same",np.all(data[:,0,:,0]>0,axis=1))]:
            for limit,values in zip(limits,data[mask].sum(axis=0)):
                (n,h,a,t),(m,k,b,u)=values
                row=[label,group,limit,mask.sum(),n,h,m,k,10000*(h/n-k/m),a,t,b,u,100*(t/a-u/b)]
                if label=="Voynich A" or limit in (1,3):
                    print(label,group,limit,h,k,round(row[8],2),t,u,round(row[13],3))
                rows.append([round(float(x),5) if isinstance(x,float) else x for x in row]+["-"]*9)
    for record in pairs_a:
        if record[2]==1:
            print(*record)
        rows.append(["Voynich A","Pair"]+["-"]*12+record)
    assert sum(r[4] for r in pairs_a)==23
    assert sum(r[4] for r in pairs_a if r[2]==1 and r[3]<=1 and r[6]=="No")==3
    with (grid.ROOT/"meaning/stack-once.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book group limit pages near hits far more delta lines yes others found points upper lower apart gap repeats letters farther common minimum".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
