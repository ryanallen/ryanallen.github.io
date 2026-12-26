"""How far do changes in measured ends reach with the old rules held fixed?

    python tools/room-recheck.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

correct=importlib.import_module("room-correct")
eleven=importlib.import_module("room-eleven")
near=importlib.import_module("room-nearer")
pile=near.pile


def wider():
    new,prior=correct.readings()
    box=correct.ink.b.boxes(set(new))
    ctrl=defaultdict(list)
    for p,part,rule,error,d in pile.models():
        if p in new and rule!="Boxes":
            ctrl[rule,error].append((d.std(axis=0,ddof=1),pile.most(d,1/3)))
    wide={r["line"]:int(r["after"]) for r in grid.read_tsv(grid.ROOT/"meaning/room-twice.tsv")
          if r["source"]=="Wide" and r["line"]!="-"}
    assert len(wide)==10
    for method,repl in [("Earlier",{}),("Wider",wide)]:
        stats=[]
        n=0
        for p in sorted(new):
            ends,u=correct.ink.rows(p,box[p])
            readings={**prior[p],**new[p]}
            vals=[]
            flags=[]
            for l,x,y in ends:
                v=x
                if l in readings:
                    n+=1
                    v=repl.get(l,readings[l])
                    if abs(v-x)>=u:
                        flags.append(l)
                vals.append(v/u)
            s=np.std(vals,ddof=1)
            c=pile.most(np.array(vals)[:,None],1/3)[0]
            stats.append((s,c,len(flags)))
            yield [p,method," ".join(flags) or "-",round(s,5),c]+["-"]*9
        assert n==115
        s,c,_=np.median(stats,axis=0)
        print(method,s,c,sum(r[2] for r in stats))
        for (rule,error),books in ctrl.items():
            assert len(books)==26
            a,b=np.median(books,axis=0)
            both=int(np.sum((a<=s)&(b<=c)))
            if both:
                print(rule,error,both)
            yield ["26 pages",method,"-",round(s,5),int(c),rule,round(error,5),"-","-","-","-",both,"-","-"]


def trials():
    items=list(near.samples())
    for r in grid.read_tsv(grid.ROOT/"meaning/room-nearer.tsv"):
        if r["group"]!="Check" or r["chosen"]!="Yes":
            continue
        rng=np.random.default_rng(356)
        made=[]
        for p,part,actual,inputs in items:
            d=near.lines(rng,*inputs,float(r["wobble"]),r["squeeze"]=="Yes")
            if part=="Check":
                made.append(near.scores(d,int(r["limit"])))
        assert len(made)==11
        yield r,near.combine(made)[:4]


def target():
    ends,_=eleven.measure()
    pages=[]
    for p,part,actual,inputs in near.samples():
        if part=="Check":
            v=np.array([a/u for a,b,u in ends[p].values()])
            pages.append([np.std(v,ddof=1),pile.most(v[:,None],1/3)[0],*actual[2:]])
    return near.combine(pages)


def counts(made,t):
    hit=np.abs(made-t[:,None])<=np.array([.1,1,.1,.25])[:,None]
    return [int(np.all(hit[:j],axis=0).sum()) for j in (2,3,4)]


def main():
    rows=list(wider())
    t=target()
    for r,made in trials():
        original=np.array([float(r[k]) for k in ("spread","together","gap","word")])
        for method,compare in [("Boxes",original),("Ruler",t)]:
            hits=counts(made,compare)
            if method=="Boxes":
                assert hits[1:]==[int(r[k]) for k in ("three","all")]
            row=["11 pages",method,"-",round(compare[0],5),int(compare[1]),"Nearer",r["wobble"],r["squeeze"],
                 r["limit"],round(compare[2],5),round(compare[3],5),*hits]
            rows.append(row)
            print(*row)
    assert all(len(r)==14 for r in rows)
    with (grid.ROOT/"meaning/room-recheck.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page kind flags spread strip rule wobble squeeze limit gap word two three four".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
