"""Compare the ruler and word boxes before trying other working pages.

    python tools/room-others.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from collections import defaultdict

length=importlib.import_module("room-length")
ink=importlib.import_module("room-ink")


def samples():
    single={r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/room-fill.tsv")
            if r["method"]=="Selected boxes" and r["page"]!="Together"}
    direct={l:(w,n,width,end) for k,p,l,w,n,width,end,*_ in length.items() if k==0}
    keys={k.split(".")[0] for k in direct}
    assert len(keys)==11 and len(single)==31 and keys<=single<=ink.selected()
    data=ink.b.boxes(single)
    for p in sorted(single):
        earlier,unit=ink.rows(p,data[p])
        index=0
        for raw in (grid.TEXT/(p+".txt")).read_text(encoding="utf8").splitlines():
            if "<->" in raw:
                continue
            for r in grid.read_page(p,raw,{}):
                if r["unit"]!="P" or r["sequence"] or r["end"]:
                    continue
                words=grid.words_of(r["body"],False)
                loc=r["locus"]
                box=data[p].get((loc,len(words)))
                if len(words)<3 or not box or box[0]!=words[-1]:
                    continue
                w,a,b,y=box
                if index<12:
                    assert earlier[index]==(loc,b,y)
                n=len(length.edge.signs({"body":w}))
                assert n and "?" not in w
                src="Eleven" if p in keys else "Twenty"
                group="First" if index<12 else "Later"
                index+=1
                yield (src,group,p,loc,w,n,(b-a)/unit,b/unit,direct.get(loc))
        assert index>=12


def tests(rows,names):
    out=[]
    for j,label in enumerate(("Sign count","Width","Same count","Same word")):
        groups=defaultdict(list)
        for p,w,n,width,end in rows:
            groups[p,n if j==2 else w if j==3 else "-"].append((n if j==0 else width,end))
        row=[*names,len(rows),label,*length.check(groups)]
        out.append([round(float(v),6) if isinstance(v,float) else v for v in row])
        print(*out[-1])
    return out


def main():
    rows=defaultdict(list)
    for src,group,p,loc,w,n,width,end,d in samples():
        for selection in (group,"Both"):
            rows[src,selection,"Boxes"].append((p,w,n,width,end))
        if d:
            assert d[:2]==(w,n) and group=="First" and src=="Eleven"
            for tool,x,y in [("Ruler",d[2],d[3]),("Boxes",width,end),("Ruler end",width,d[3]),
                             ("Ruler width",d[2],end)]:
                rows[src,"Matched",tool].append((p,w,n,x,y))
    assert len(rows["Eleven","Matched","Ruler"])==130
    out=[]
    for k,v in sorted(rows.items()):
        data=tests(v,k)
        if k==("Eleven","Matched","Ruler"):
            assert data[1][8]==-.244411
        out.extend(data)
    with (grid.ROOT/"meaning/room-others.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("set sample tool total test pages groups used score low high tries below above".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
