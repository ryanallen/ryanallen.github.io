"""Keep the same measured lines and replace only readings checked by eye.

    python tools/room-correct.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

pile=importlib.import_module("room-pile")
ink=pile.share.sizes.ink


def readings():
    new=defaultdict(dict)
    prior=defaultdict(dict)
    for row in grid.read_tsv(grid.ROOT/"meaning/room-misses.tsv"):
        if row["position"]=="Last":
            new[row["page"]][row["line"]]=int(row["limit"])
    for src in ["room-ruler","room-agree","room-hard"]:
        for r in grid.read_tsv(grid.ROOT/f"meaning/{src}.tsv"):
            if r["page"] not in new or r.get("kind","First")!="First" or r["call"]=="Unclear":
                continue
            p=r["page"]
            assert r["line"] not in prior[p]
            prior[p][r["line"]]=int(r["left"])+int(r["call"])
    assert len(new)==26
    return new,prior


def main():
    new,prior=readings()
    boxes=ink.b.boxes(set(new))
    values=defaultdict(list)
    rows=[]
    overlaps=[]
    for p,latest in sorted(new.items()):
        ends,u=ink.rows(p,boxes[p])
        source={l:x for l,x,y in ends}
        overlap=[abs(latest[k]-prior[p][k]) for k in latest if k in prior[p]]
        overlaps.extend(overlap)
        for name,repl in [("Boxes",{}),("One check",latest),("Earlier",prior[p]),("Both",{**prior[p],**latest})]:
            assert set(repl)<=set(source)
            x=np.array(list({**source,**repl}.values()))/u
            a=np.std(x,ddof=1)
            b=pile.most(x[:,None],1/3)[0]
            values[name].append((len(repl),a,b))
            rows.append([p,name,len(repl),round(a,5),b,overlap[0] if overlap else "-",*(["-"]*7)])
    print("Overlap errors",overlaps)
    control=defaultdict(list)
    for p,part,method,err,rest in pile.models():
        if p in new and method!="Boxes":
            control[method,err].append([rest.std(axis=0,ddof=1),pile.most(rest,1/3)])
    summaries=[]
    for name,items in values.items():
        n,a,b=zip(*items)
        s=np.median(a)
        c=np.median(b)
        print(name,sum(n),round(s,5),c,sum(x<=2.45 for x in a))
        for (method,err),books in control.items():
            assert len(books)==len(items)==26
            x,y=np.median(books,axis=0)
            joint=int(np.sum((x<=s)&(y<=c)))
            summaries.append(["Together",name,sum(n),round(s,5),c,"-",method,round(err,5),round(np.median(x),5),
                              np.median(y),int(np.sum(x<=s)),int(np.sum(y<=c)),joint])
            if name in ["Boxes","Both"]:
                print(method,round(err,3),joint)
    with (grid.ROOT/"meaning/room-correct.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page source eyes spread crowd gap writer error made pile tight few both".split())
        w.writerows(summaries+rows)
    print(len(rows)+len(summaries))


if __name__=="__main__":
    main()
