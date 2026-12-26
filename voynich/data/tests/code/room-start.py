"""How far do the starts move at the same breaks as the ends?

    python tools/room-start.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

step=importlib.import_module("room-step")
left={"f116r":[240,229,219,235,235,244,229,239,240,257,237,239],
      "f84r":[270,262,284,264,262,269,273,273,287,288,145,1103]}


def shift(p,name,x,y,lower):
    out=[]
    for method in [np.mean,np.median]:
        for v in (x,y,y-x):
            out.append(method(v[lower])-method(v[~lower]))
    return [p,name,"-","-","-","-","-",sum(~lower),sum(lower),*out]


def main():
    boxes=step.eleven.ink.b.boxes(set(left))
    rows=[]
    details=[]
    for p,loc,right,y in step.pages():
        if p not in left:
            continue
        lines={r["locus"]:r for r in grid.read_page(p,(grid.TEXT/(p+".txt")).read_text(encoding="utf8"),{})
               if r["locus"] in loc and r["unit"]=="P"}
        numbers=[int(l.split(".")[1]) for l in loc]
        assert numbers==({"f116r":[2,5,7,8,10,11,12,13,15,16,19,21],
                          "f84r":[13,17,18,20,24,27,28,29,30,31,36,39]}[p])
        lower=np.array(numbers)>(8 if p=="f116r" else 24)
        _,unit=step.eleven.ink.rows(p,boxes[p])
        x=np.array(left[p])/unit
        initial=np.array([lines[l]["start"] for l in loc])
        have=np.array([(l,1) in boxes[p] for l in loc])
        fitted=np.array([boxes[p].get((l,1),[None,-1])[1] for l in loc])
        for i,l in enumerate(loc):
            details.append([p,l,grid.words_of(lines[l]["body"],False)[0],"Yes" if initial[i] else "No",
                            left[p][i],fitted[i] if have[i] else "-",round(right[i]*unit)]+["-"]*8)
        rows.append(shift(p,"All",x,right,lower))
        rows.append(shift(p,"Inside",x[~initial],right[~initial],lower[~initial]))
        rows.append(shift(p,"Matched",x[have],right[have],lower[have]))
        rows.append(shift(p,"Boxes",fitted[have]/unit,right[have],lower[have]))
        if p=="f84r":
            for title,mask in [("Above figures",np.array(numbers)<36),
                               ("Inside above figures",(np.array(numbers)<36)&~initial)]:
                rows.append(shift(p,title,x[mask],right[mask],lower[mask]))
    lo=np.arange(12)>=6
    x=np.tile([1,-.5,0,.5,-1,0],2)
    y=np.tile([44,45,43,45,44,43],2)
    rows.append(shift("Drawn","Move",x+3*lo,y+3*lo,lo))
    rows.append(shift("Drawn","Widen",x,y+3*lo,lo))
    assert rows[-2][-6:]==[3,3,0]*2 and rows[-1][-6:]==[0,3,3]*2
    with (grid.ROOT/"meaning/room-start.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page sample word initial left box right upper lower start finish width a b c".split())
        for row in rows+details:
            r=[round(float(v),5) if isinstance(v,float) else v for v in row]
            if row[2]=="-":
                print(*r)
            w.writerow(r)
    print(len(rows)+len(details))


if __name__=="__main__":
    main()
