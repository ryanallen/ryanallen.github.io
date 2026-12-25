"""Check the raw horizontal shifts along the writing instead of the image edge.

    python tools/whole-slope.py sources/corpora
"""
from itertools import combinations
from statistics import median
from math import hypot
import importlib
import csv
import grid

ink=importlib.import_module("whole-ink")


def row(boxes,locus,place):
    points=[((lo+hi)/2,y) for (l,n),(w,lo,hi,y) in boxes.items() if l==locus and n!=place]
    slopes=[(v-y)/(u-z) for (z,y),(u,v) in combinations(points,2) if abs(u-z)>=200]
    return slopes,points


def main():
    table=[]
    for d,p,a,c,u,v,w in ink.cases(range(1,6)):
        if (a,d) not in ink.left:
            continue
        boxes=ink.coords[p]
        x,y=ink.left[a,d]
        i,top=row(boxes,a,u)
        j,bottom=row(boxes,c,v)
        if not i+j or not top or not bottom:
            print("Missing",a)
            continue
        slope=median(i+j)
        height=median(t+slope*(y-z) for z,t in bottom)-median(t+slope*(x-z) for z,t in top)
        change=(y-x+slope*height)/hypot(1,slope)
        widths=[(hi-lo)/n for word,lo,hi,_ in boxes.values()
                if (n:=len(ink.q.maker.edge.signs({"body":word})))]
        typical=median(widths)
        local=[(boxes[l,k][2]-boxes[l,k][1])/len(ink.q.maker.edge.signs({"body":w}))
               for l,k in ((a,u),(c,v)) if (l,k) in boxes and boxes[l,k][0]==w]
        screen="Fold" if p in {"f89r1","f89r2","f86v5"} else "Drawing" if a=="f75v.17" else "Plain"
        table.append([a,c,d,screen,round(slope,4),round(height,1),y-x,round(change,2),round(typical,2),
                      round(median(local),2) if local else "Missing"])
    for adjacent in (True,False):
        for plain in (False,True):
            part=[r for r in table if (r[2]==1)==adjacent and (not plain or r[3]=="Plain")]
            print(adjacent,plain,len(part),sum(abs(r[6])<=r[8] for r in part),
                  sum(abs(r[7])<=r[8] for r in part),
                  sum(r[9]!="Missing" and abs(r[7])<=r[9] for r in part),sum(r[9]!="Missing" for r in part))
    print("Switches",[r for r in table if (abs(r[6])<=r[8])!=(abs(r[7])<=r[8])])
    with (grid.ROOT/"meaning/whole-slope.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("upper lower lines type slope depth raw distance page word".split())
        wr.writerows(table)


if __name__=="__main__":
    main()
