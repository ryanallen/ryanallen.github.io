"""Compare repeated readings of the ends on the eleven check pages.

    python tools/room-twice.py sources/corpora
"""
import csv
from collections import defaultdict
import grid
import importlib
import numpy as np

eleven=importlib.import_module("room-eleven")
pile=eleven.pile


def comparisons():
    ends,checks=eleven.measure()
    cards={r[3]:r[2] for r in checks if r[1]=="First"}
    rows=[]
    for name in ("room-ruler","room-agree","room-hard","room-misses"):
        for r in grid.read_tsv(grid.ROOT/f"meaning/{name}.tsv"):
            if r["page"] not in ends or r.get("kind","First")!="First" or r.get("call")=="Unclear":
                continue
            if name=="room-misses":
                if r["position"]!="Last":
                    continue
                old=int(r["limit"])
            else:
                old=int(r["left"])+int(r["call"])
            p,l=r["page"],r["line"]
            x=ends[p][l][0]
            rows.append([p,l,cards[l],name,old,x,x-old])
    return ends,rows

def difficult():
    updated={"f83v.3":2500,"f75v.46":2461,"f80v.3":2330,"f103v.5":2514,"f115r.17":2241,
             "f111r.1":2078,"f108r.1":2247,"f76r.21":2291,"f107v.2":2407,"f83r.15":2179}
    read=lambda name:grid.read_tsv(grid.ROOT/f"meaning/{name}.tsv")
    lines={r["line"]:r for r in read("room-cluster") if r["line"]!="Test"}
    assert set(updated)=={r["line"] for r in read("room-hard")
                          if r["page"]!="Drawn" and r["group"]!="-" and r["agree"]=="Yes"}
    old={r["line"]:int(r["left"])+int(r["call"]) for name in ("room-ruler","room-agree","room-hard")
         for r in read(name) if r["page"]!="Drawn" and r.get("kind","First")=="First" and r["call"]!="Unclear"}
    hard=[r for r in read("room-three") if r["sample"]=="Hard"]
    assert len(hard)==84
    for l,v in updated.items():
        found=int(lines[l]["found"])
        yield [lines[l]["page"],l,"-","Wide",old[l],v,v-old[l],abs(v-found),abs(old[l]-found)]+["-"]*5
    for mode,values in [("First look",old),("Wide",{**old,**updated})]:
        errors=[abs(values[k]-int(lines[k]["found"])) for k in updated]
        pairs=[abs(values[r["first"]]-values[r["second"]])/float(lines[r["first"]]["sign"]) for r in hard]
        groups=defaultdict(list)
        for l,r in lines.items():
            groups[r["page"]].append(values.get(l,int(r["box"]))/float(r["sign"]))
        assert len(groups)==31 and all(len(v)==12 for v in groups.values())
        spread=np.median([np.std(v,ddof=1) for v in groups.values()])
        print(mode,errors,"close",sum(e<=5 for e in errors),"far",sum(e>35 for e in errors),
              "close upper",sum(e<=10 for e in errors),"far lower",sum(e>40 for e in errors),
              "pairs",np.mean(pairs),"spread",spread)
        yield ["31 pages","-","-",mode]+["-"]*5+[round(spread,5),"-","-","-",round(np.mean(pairs),5)]


def main():
    ends,checks=comparisons()
    rows=[r+["-"]*7 for r in checks]+list(difficult())
    old={l:y for p,l,card,name,y,x,g in checks}
    assert len(checks)==51 and len(old)==48
    controls=defaultdict(list)
    for p,part,rule,error,d in pile.models():
        if part=="Check" and rule!="Boxes":
            controls[rule,error].append((d.std(axis=0,ddof=1),pile.most(d,1/3)))
    for method,replace in [("Eleven",{}),("Earlier",old)]:
        stats=[]
        for p,lines in ends.items():
            values=np.array([replace.get(l,x)/u for l,(x,b,u) in lines.items()])
            stats.append([values.std(ddof=1),pile.most(values[:,None],1/3)[0]])
        s,c=np.median(stats,axis=0)
        for (rule,error),books in controls.items():
            a,b=np.median(books,axis=0)
            both=int(np.sum((a<=s)&(b<=c)))
            rows.append(["11 pages","-","-",method]+["-"]*5+[round(s,5),int(c),rule,round(error,5),both])
            if error==.5:
                print(method,rule,s,c,both)
    with (grid.ROOT/"meaning/room-twice.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line card source before after change miss prior spread strip rule wobble score".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
