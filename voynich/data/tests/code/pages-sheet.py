"""Repeat the comparison at equal distances without pages on a common leaf or sheet.

    python tools/pages-sheet.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
from statistics import mean

apart = importlib.import_module("pages-apart")
grid = apart.grid


def books(rng,meta,words,info,kind,needed):
    piles = defaultdict(list)
    for p,(hand,style,section,_,_) in meta.items():
        piles[hand,style,section if kind=="Section" else None].extend(words[p])
    for i in range(500):
        local = {}
        book = {}
        for p in sorted(needed):
            h,s,t,_,_ = meta[p]
            pool = piles[h,s,t if kind=="Section" else None]
            if kind in ("Leaf","Sheet"):
                key = (h,s,info[p][int(kind=="Sheet")])
                if key not in local:
                    local[key] = rng.choices(pool,k=150)
                pool = local[key]
            book[p] = rng.choices(pool,k=len(words[p]))
        yield book


def main():
    rng = random.Random(216)
    meta,words = apart.sample()
    info = {r["page"]:(r["leaf"],r["sheet"]) for r in grid.read_tsv(grid.ORDERS)
            if r["order"]=="present" and r["page"] in meta}
    pairs = apart.layout(meta,"Equal distance")
    needed = {q for p,(a,b) in pairs.items() for q in (p,*a,*b)}
    keep = {"All":[],"Separate leaves":[],"Separate sheets":[]}
    scores = apart.score(words,pairs)
    details = []
    for i,(p,(a,b)) in enumerate(pairs.items()):
        assert len(a)==len(b)==1
        keep["All"].append(i)
        tags = []
        for j,key in enumerate(("Separate leaves","Separate sheets")):
            left,right = (info[p][j]==info[q][j] for q in (a[0],b[0]))
            tags.append("Both" if left and right else "Same section" if left else "Other" if right else "Neither")
            if not left and not right:
                keep[key].append(i)
        x,y = scores[i]
        details.append([p,a[0],b[0],*tags,f"{x:.4f}",f"{y:.4f}"])
    rows = []
    def add(name,results):
        for label,indices in keep.items():
            vals = [tuple(map(mean,zip(*(s[i] for i in indices)))) for s in results]
            x,y = map(mean,zip(*vals))
            actual = mean(scores[i][0]-scores[i][1] for i in indices)
            hits = sum(a-b>=actual-1e-12 for a,b in vals)
            rows.append([label,name,len(indices),len(vals),f"{x:.4f}",f"{y:.4f}",f"{x-y:.4f}",hits])
    add("Manuscript",[scores])
    for kind in ("Hand","Section","Leaf","Sheet"):
        add(kind,[apart.score(book,pairs) for book in books(rng,meta,words,info,kind,needed)])
    for file,header,data in (("pages-sheet","scope book centers trials same other diff hits",rows),
                             ("pages-trios","center same other leaf sheet first second",details)):
        with (grid.ROOT/f"meaning/{file}.tsv").open("w",encoding="utf8",newline="") as f:
            w = csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(header.split())
            w.writerows(data)
        print(*data,sep="\n")


if __name__=="__main__":
    main()
