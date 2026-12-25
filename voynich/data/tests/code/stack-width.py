"""How much alignment survives trading positions separately at line starts?

    python tools/stack-width.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
from itertools import combinations
import numpy as np

b = importlib.import_module("stack-boxes")
grid = b.grid
TOL = (0.5, 1, 2)
KINDS = ("Both inside", "One at the start", "Both at the start")


def starts(lines, boxes):
    locs, width = b.spots(lines, boxes)
    for i, line in enumerate(lines):
        words = grid.words_of(line["body"], False)
        box = boxes.get((line["locus"], 1))
        if box and len(words)>1 and box[0]==words[0]:
            run = sum((b.edge.signs({"body":w}) for w in words[:-1]), ())[:6]
            size = len(b.edge.signs({"body":words[0]}))
            if size and len(run)==6 and "?" not in run:
                locs.append((run,i,0,box[1],box[3],size))
    return sorted(locs,key=lambda r:r[1:3]),width


def page(locs, width, rng, trials=500):
    out = np.zeros((3,3,trials+2),dtype=int)
    groups, pool = defaultdict(list),defaultdict(list)
    for i,(run,line,pos,x,y,size) in enumerate(locs):
        groups[run].append(i)
        pool[pos==0,size].append(i)
    columns = np.tile([r[3] for r in locs],(trials+1,1))
    for g in pool.values():
        if len(g)>1:
            columns[1:,g] = rng.permuted(columns[1:,g],axis=1)
    for group in groups.values():
        for i,j in combinations(group,2):
            u,v = locs[i],locs[j]
            if v[1]!=u[1]+1 or v[4]<=u[4]:
                continue
            kind = int(u[2]==0)+int(v[2]==0)
            delta = abs(columns[:,i]-columns[:,j])
            for k,multiple in enumerate(TOL):
                out[k,kind,0] += 1
                out[k,kind,1:] += delta<=multiple*width
    return out


def main():
    rng = np.random.default_rng(180)
    toy = [(tuple("rabbit"),i,0,20+8*(i%2),i*50,6) for i in range(4)]
    toy += [(tuple("rabbit"),4,4,36,200,6)]
    test = page(toy,10,rng)
    assert list(test[:,2,1])==[0,3,3] and list(test[:,1,1])==[0,1,1]
    assert (test[1,2,1:]==3).all()
    meta = {r["page"]:r["currier"] for r in grid.read_tsv(grid.HOLDOUT)
            if r["set"]=="development" and r["currier"] in ("A","B")}
    coords = b.boxes(meta)
    pages = defaultdict(list)
    for row in grid.read_voynich():
        if row["page"] in meta and row["unit"]=="P" and not row["sequence"] and b.edge.signs(row):
            pages[row["page"]].append(row)
    out = []
    for style in "AB":
        samples = {}
        for key in sorted(pages):
            if meta[key]!=style or len(pages[key])<2:
                continue
            locs, width = starts(pages[key],coords[key])
            if width:
                samples[key] = page(locs,width,rng)
        for i,width in enumerate(TOL):
            for j,kind in enumerate(KINDS):
                scores = np.array([v[i,j] for v in samples.values()])
                total = scores.sum(axis=0)
                mixed = total[2:]
                difference = scores[:,1]-scores[:,2:].mean(axis=1)
                most = difference.argmax()
                out.append([style,kind,width,*total[:2],f"{mixed.mean():.3f}",sum(mixed>=total[1]),
                            max(scores[:,1]),list(samples)[most] if difference[most]>0 else "None",
                            f"{difference.sum()-difference[most]:.3f}"])
                print(*out[-1])
    with (grid.ROOT/"meaning/stack-width.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("style kind width pairs hits traded high most page rest".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
