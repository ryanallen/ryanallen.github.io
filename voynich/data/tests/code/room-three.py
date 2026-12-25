"""Compare three sampled line endings with the longer sample and with drawings.

    python tools/room-three.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import itertools
import random
from statistics import mean,median,stdev

edge=importlib.import_module("room-edge")


def spread(vals):
    return round(stdev(vals),5)


def invented():
    rng=random.Random(322)
    for drift in (0,2,5):
        for j in range(800):
            caps,rows=edge.make(rng,drift)
            true=[sum(map(sum,line))/10+len(line)-1 for line in rows[:12]]
            seen=[x+rng.randint(-3,3)/33 for x in true]
            sampled=rng.sample(seen,3)
            yield ["Drawn",drift,j,"-","-",spread(true),spread(sampled),"-","-"]


def observed():
    rough={r["page"]:float(r["spread"]) for r in grid.read_tsv(grid.ROOT/"meaning/room-steady.tsv")
           if r["phase"]=="Voynich" and r["passed"]=="1"}
    lines={r["line"]:r for r in grid.read_tsv(grid.ROOT/"meaning/room-cluster.tsv") if r["page"] in rough}
    centers={k:median(int(r["box"]) for r in lines.values() if r["page"]==k) for k in rough if any(
        r["page"]==k for r in lines.values())}
    pages=defaultdict(list)
    for source in ("room-ruler","room-agree","room-hard"):
        for r in grid.read_tsv(grid.ROOT/f"meaning/{source}.tsv"):
            if r.get("kind","First")!="First" or r["page"]=="Drawn" or r["call"]=="Unclear":
                continue
            l=r["line"]
            p=r["page"]
            z=lines[l]
            width=float(z["sign"])
            assert z["page"]==p
            pages[p].append((l,(int(r["left"])+int(r["call"])-centers[p])/width,
                             (int(z["box"])-centers[p])/width,source=="room-hard"))
    for key,rows in sorted(pages.items()):
        assert len(rows)==len({r[0] for r in rows})
        basic=[r for r in rows if not r[3]]
        hard=[r for r in rows if r[3]]
        if len(basic)==3:
            yield ["Scan","-",key," ".join(r[0] for r in basic),"-",rough[key],spread([r[1] for r in basic]),
                   spread([r[2] for r in basic]),"-"]
        for a,b in itertools.combinations(basic,2):
            other=[abs(a[1]-t[1]) for k,items in pages.items() if k!=key for t in items if not t[3]]
            yield ["Pair","-",key,a[0],b[0],"-",round(abs(a[1]-b[1]),5),round(abs(a[2]-b[2]),5),round(mean(other),5)]
        for a,b in itertools.product(hard,basic):
            yield ["Hard","-",key,a[0],b[0],"-",round(abs(a[1]-b[1]),5),round(abs(a[2]-b[2]),5),"-"]


def main():
    threshold=float(next(iter(grid.read_tsv(grid.ROOT/"meaning/room-steady.tsv")))["cutoff"])
    rows=list(invented())
    for d in (0,2,5):
        data=[r for r in rows if r[1]==d]
        print(d,[(sum(r[j]<=threshold for r in data),median(r[j] for r in data)) for j in (5,6)],flush=True)
    rows+=list(observed())
    for key in ("Scan","Pair","Hard"):
        group=[r for r in rows if r[0]==key]
        print(key,len(group),len({r[2] for r in group}),sum(r[6]>r[7] for r in group))
        for j in (5,6,7,8):
            values=[r[j] for r in group if r[j]!="-"]
            if values:
                print(j,median(values),round(mean(values),4),sum(v<=threshold for v in values))
    with (grid.ROOT/"meaning/room-three.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sample drift page first second dozen ruler box other".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
