"""Compare estimated leftmost ink in the Yale images to one sign on that page.

    python tools/whole-ink.py sources/corpora
"""
import csv
from statistics import median
import grid
from collections import defaultdict
import importlib
q=importlib.import_module("whole-places")
b=importlib.import_module("stack-boxes")
keys,_=q.maker.working()
coords=b.boxes(keys)
by=defaultdict(list)
for r in grid.read_voynich():
 if r["unit"]=="P" and not r["sequence"] and r["page"] in keys and q.maker.edge.signs(r): by[r["page"]].append(r)
def cases(gaps):
 for gap in gaps:
  for p,lines in sorted(by.items()):
   for a,c in zip(lines,lines[gap:]):
    for x,y,u,v,w in q.compare(a,c):
     yield gap,p,a['locus'],c['locus'],u+1,v+1,w


# Upper and lower word, estimated from native pixel views. Coordinates
# start at the left edge of the full image, including on foldouts.
left={
    ("f103r.30",1):(1081,1015), ("f107v.43",1):(931,1053),
    ("f112r.11",1):(888,975), ("f116r.7",1):(879,856),
    ("f75v.14",1):(1321,1288), ("f78r.7",1):(925,909),
    ("f78r.21",1):(582,557), ("f80v.29",1):(1054,1036),
    ("f83r.20",1):(412,426), ("f83v.18",1):(1695,1672),
    ("f86v5.9",1):(1503,1541), ("f89r1.19",1):(3527,3578),
    ("f89r2.6",1):(5921,5889),
    ("f107v.8",2):(896,922), ("f107v.36",2):(1107,1125),
    ("f116r.7",2):(879,779), ("f107v.17",3):(1156,1134),
    ("f112r.13",3):(840,834), ("f116r.35",3):(486,453),
    ("f78r.5",3):(1075,909), ("f80v.28",3):(1548,1582),
    ("f112r.9",4):(761,840), ("f80v.29",4):(1279,1254),
    ("f103r.48",5):(1217,1170), ("f107v.19",5):(722,675),
    ("f75v.17",5):(985,978),
}


def main():
    near={p for _,p,*_ in cases([1])}
    out=[]
    for d,p,a,c,u,v,w in cases(range(1,6)):
        if p not in near:
            continue
        x,y=left[a,d]
        widths=[(hi-lo)/n for word,lo,hi,_ in coords[p].values()
                if (n:=len(q.maker.edge.signs({"body":word})))]
        width=median(widths)
        kind="Foldout" if p in {"f89r1","f89r2","f86v5"} else "Across drawing" if a=="f75v.17" else "Single page"
        out.append([a,c,w,d,kind,x,y,y-x,round(width,3),*["Yes" if abs(y-x)<=width+step else "No"
                                                       for step in (0,-5,5)]])
    assert len(out)==len(left)==26
    for select in [out[:13],out[13:]]:
        for group in (select,[r for r in select if r[4]=="Single page"]):
            print(len(group),[sum(r[i]=="Yes" for r in group) for i in (9,10,11)])
    with (grid.ROOT/"meaning/whole-ink.tsv").open("w",encoding="utf8",newline="") as f:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("top lower word gap kind x y diff width match tight loose".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
