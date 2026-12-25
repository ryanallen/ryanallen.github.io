"""Which repeated openings fall next to each other on the B pages?

    python tools/first-neighbors.py sources/corpora
"""
from collections import Counter,defaultdict
import importlib
import csv
import numpy as np
import grid

wc=importlib.import_module("whole-counts")
signs=wc.ink.q.maker.edge.signs
pages={p for p,c in wc.ink.keys.items() if c=="B"}
draws=20000


def corpora():
    yield "ZL",grid.read_voynich()
    for tag,f in [("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        yield tag,wc.readers.read(f,pages)


def read(lines,split):
    by=defaultdict(list)
    freq=Counter()
    for r in lines:
        if r["page"] in pages and r["unit"]=="P" and not r["sequence"] and signs(r):
            w=grid.words_of(r["body"],split)
            by[r["page"]].append((r["locus"],r["start"],w))
            freq.update(w)
    return by,freq


def clean(w):
    return "?" not in w and "@" not in w


def long(w):
    return len(signs({"body":w}))>=7


def run(by,freq,keep,n,rng):
    scores=np.zeros((4,n+1),dtype=int)
    options=Counter()
    for p,lines in sorted(by.items()):
        heads=[ws[0] for _,_,ws in lines]
        count=Counter(heads)
        if max(count.values())<2:
            continue
        total=Counter(w for _,_,ws in lines for w in ws)
        flags=[r[1] if keep else False for r in lines]
        names=sorted(set(heads))
        ix={w:i for i,w in enumerate(names)}
        codes=np.array([ix[w] for w in heads],dtype=np.int32)
        longword=np.array([long(w) for w in names])
        rare=np.array([1<=freq[w]-total[w]<=4 for w in names])
        ok=np.array([clean(w) and count[w]>1 for w in names])
        criteria=[ok,ok & longword,ok & rare,ok & longword & rare]
        for j,c in enumerate(criteria):
            options[j]+=int(c.sum())
        panel=np.tile(codes,(n+1,1))
        for kind in set(flags):
            cols=np.flatnonzero(np.array(flags)==kind)
            if len(cols)>1:
                panel[1:,cols]=rng.permuted(panel[1:,cols],axis=1)
        ii,jj=np.nonzero(panel[:,1:]==panel[:,:-1])
        hits=panel[ii,jj]
        for j,c in enumerate(criteria):
            scores[j]+=np.bincount(ii[c[hits]],minlength=n+1)
    return [(options[i],int(a[0]),round(float(a[1:].mean()),4),int((a[1:]>=a[0]).sum()))
            for i,a in enumerate(scores)]


def main():
    rows=[]
    for tag,raw in corpora():
        data=list(raw)
        for split in (False,True):
            by,freq=read(data,split)
            other=[(l,ws.index("solkeedy")+1,ws[:2]) for lines in by.values()
                   for l,_,ws in lines if "solkeedy" in ws]
            print(tag,split,other)
            for keep in (False,True):
                if keep and not any(first for lines in by.values() for _,first,_ in lines):
                    continue
                result=run(by,freq,keep,draws,np.random.default_rng(265))
                print(tag,split,keep,result)
                for label,r in zip(["All","Long","Rare","Long and rare"],result):
                    rows.append([tag,"Split" if split else "Join","Keep" if keep else "Mix",label,*r])
    with (grid.ROOT/"meaning/first-neighbors.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy gaps starts kind options seen mean high".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
