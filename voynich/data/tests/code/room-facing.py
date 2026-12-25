"""Compare gaps with the same two facing signs, without reusing a line.

    python tools/room-facing.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import random
from statistics import mean,median

slots=importlib.import_module("room-slots")
edge=slots.ink.b.edge


def groups():
    records=list(grid.read_tsv(grid.ROOT/"meaning/room-move.tsv"))
    allowed={r["line"] for r in records}
    lines={}
    for r in grid.read_voynich():
        if r["locus"] not in allowed or r["unit"]!="P" or r["sequence"]:
            continue
        w=grid.words_of(r["body"],False)
        tail=[edge.signs({"body":s}) for s in w[-3:]]
        lines[r["locus"]]=(r["page"],r["hand"],[(a[-1],b[0]) for a,b in zip(tail,tail[1:])][::-1])
    assert set(lines)==allowed
    return lines,records


def matches(lines,same,rng):
    options=defaultdict(list)
    for l,(page,h,signs) in sorted(lines.items()):
        options[page if same else h,signs[1]].append(l)
    order=sorted(lines)
    rng.shuffle(order)
    used=set()
    for l in order:
        if l in used:
            continue
        page,h,signs=lines[l]
        candidates=[t for t in options[page if same else h,signs[0]] if t!=l and t not in used]
        if not candidates:
            continue
        partner=rng.choice(candidates)
        used.update((l,partner))
        yield l,partner


def effects(selected,values):
    return [float(values[a][0])-float(values[b][1]) for a,b in selected
            if values[a][0]!="Missing" and values[b][1]!="Missing"]


def simulate(lines):
    # Two vertical marks, with distance determined entirely by their facing signs.
    rng=random.Random(315)
    widths={key:rng.randrange(6,36) for key in sorted({s for p,h,signs in lines.values() for s in signs})}
    gaps={}
    for l,(p,h,signs) in lines.items():
        pair=[]
        for s in signs:
            a=widths[s]
            x=65-a//2
            trace=np.zeros(130,dtype=bool)
            trace[x-8:x]=True
            trace[x+a:x+a+8]=True
            pair.append(slots.gap(trace,65,40))
        gaps[l]=pair
    return gaps


def main():
    lines,raw=groups()
    values=defaultdict(dict)
    for r in raw:
        for key in ["Writing","Below"]:
            values[key,r["level"],r["center"]][r["line"]]=(
                (r["last"],r["prior"]) if key=="Writing" else (r["down"],r["before"]))
        values["Boxes","Both","Middle"][r["line"]]=r["box"],r["earlier"]
    values["Drawn","Both","Middle"]=simulate(lines)
    rows=[]
    for same in (True,False):
        rng=random.Random(315)
        arrangements=[list(matches(lines,same,rng)) for _ in range(500)]
        for key,data in values.items():
            trials=[effects(m,data) for m in arrangements]
            current=trials[0]
            assert current
            changes=[mean(t) for t in trials if t]
            control=np.random.default_rng(315).choice([-1,1],size=(10000,len(current)))@np.array(current)
            row=["Page" if same else "Hand",*key,len(arrangements[0]),len(current),
                 sum(d<0 for d in current),sum(d>0 for d in current),round(mean(current),4),
                 int(sum(control<=sum(current)+1e-8)),round(median(changes),4),sum(x<0 for x in changes),len(changes)]
            rows.append(row)
            if key[0]=="Drawn":
                assert all(x==0 for x in changes)
            if key[1]!="15":
                print(*row)
    with (grid.ROOT/"meaning/room-facing.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group where level center matches used smaller larger mean high middle negative tries".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
