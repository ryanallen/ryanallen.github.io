"""Test the effect of reading the line below on f83v.

    python tools/room-below.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

correct=importlib.import_module("room-correct")
p="f83v"
line="f83v.3"


def read(name):
    return grid.read_tsv(grid.ROOT/f"meaning/{name}.tsv")


def main():
    new,old=correct.readings()
    x=new[p][line]
    y=old[p][line]
    assert (x,y)==(2500,2589)
    used=[r for r in read("room-hard") if r["page"]!="Drawn" and r["agree"]=="Yes" and r["group"]!="-"]
    other=[int(r["group"]) for r in used if r["line"]!=line]
    assert len(used)==10 and len(other)==9
    dark,=[int(r["dark"]) for r in read("room-ink") if r["line"]==line]
    cl,=[r for r in read("room-cluster") if r["line"]==line]
    group=int(cl["found"])
    scale=float(cl["sign"])
    hard=[r for r in read("room-three") if r["sample"]=="Hard"]
    basic=[float(r["ruler"]) for r in hard if r["first"]!=line]
    together=[old[p][r["second"]] for r in hard if r["first"]==line]
    assert len(together)==3 and len(hard)==84
    rest=[float(r["spread"]) for r in read("room-fill") if r["method"]=="Include hardest"
          and r["page"] not in {p,"Together"}]
    assert len(rest)==30
    ends,width=correct.ink.rows(p,correct.ink.b.boxes({p})[p])
    rows=[]
    for label,v in [("Line 3",x),("Line 4",y)]:
        for move in [0,-5,5]:
            call=v+move
            errors=other+[abs(group-call)]
            avg=np.mean(basic+[abs(call-z)/scale for z in together])
            coords={**{k:t for k,t,_ in ends},**old[p],line:call}
            spread=np.std(list(coords.values()),ddof=1)/width
            rows.append([label,move,call,abs(call-dark),abs(call-group),len(errors),sum(k<=5 for k in errors),
                         sum(k>35 for k in errors),round(avg,5),round(spread,5),round(np.median(rest+[spread]),5)])
            print(*rows[-1])
    with (grid.ROOT/"meaning/room-below.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("line shift reading dark group used close far pairs spread median".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
