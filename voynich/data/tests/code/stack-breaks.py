"""Where is the first space inside each repeat of six signs?

    python tools/stack-breaks.py sources/corpora
"""
from collections import defaultdict, Counter
import csv
import grid
import importlib
import numpy as np

mix=importlib.import_module("stack-mix")


def check(page,pairs,rng,totals,examples):
    codes={}
    lines={i:mix.shuffle(page[i],rng,codes,True) for i in sorted({k for p in pairs for k in p})}
    for j,i in pairs:
        a,u,x=lines[j]
        b,v,y=lines[i]
        same=(a[:,:,None]==b[:,None,:])&u[:,:,None]&v[:,None,:]
        t,r,s=np.nonzero(same)
        if not len(t):
            continue
        upper=x[t,r]
        lower=y[t,s]
        groups=np.where(upper==lower,upper,0)
        mask=groups<6
        d=int(i-j>1)
        np.add.at(totals[d],(groups[mask],t[mask]),1)
        for n in np.flatnonzero(mask&(t==0)):
            w=tuple("".join(g) for g in page[j] if g)
            z=tuple("".join(g) for g in page[i] if g)
            examples[d,groups[n]][w[r[n]],z[s[n]]]+=1


def main():
    rng=np.random.default_rng(387)
    toy=[tuple("a"),tuple("bcdefgh"),tuple("a"),tuple("bcdefgh")]
    mix.totals(rng,[toy,toy],[(0,1)])
    data=defaultdict(lambda:np.zeros((2,6,mix.N+1),dtype=int))
    words=defaultdict(lambda:defaultdict(Counter))
    for name,page,pairs in mix.samples():
        if pairs:
            check(page,pairs,rng,data[name],words[name])
    old={r["book"]:r for r in grid.read_tsv(grid.ROOT/"meaning/stack-mix.tsv")
         if r["kind"]=="Across" and r["unit"]=="Starts"}
    rows=[]
    for name,values in data.items():
        for d,distance in enumerate(["Near","Far"]):
            total=values[d].sum(axis=0)
            assert total[0]==int(old[name][("hits","more")[d]])
            assert np.isclose(total[1:].mean(),float(old[name][("one","two")[d]]))
            for k,label in enumerate(["Different",1,2,3,4,5,"Any"]):
                counts=values[d,k] if k<6 else total
                obs,draws=counts[0],counts[1:]
                seen=words[name][d,k] if k<6 else sum((words[name][d,l] for l in range(6)),Counter())
                assert sum(seen.values())==obs
                if draws.sum()==0 and obs==0 and k!=6:
                    continue
                lead="None"
                if seen:
                    (a,b),n=seen.most_common(1)[0]
                    lead=a if a==b else a+" / "+b
                r=[name,distance,label,obs,np.mean(draws),*np.quantile(draws,[.025,.975]),
                   len(draws),sum(draws>=obs),sum(draws<=obs),len(seen),lead,max(seen.values(),default=0)]
                rows.append([round(float(v),4) if isinstance(v,float) else v for v in r])
                print(*rows[-1])
    with (grid.ROOT/"meaning/stack-breaks.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book distance first hits mixed low high trials more less types word count".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
