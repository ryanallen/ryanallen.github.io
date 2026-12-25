"""Compare the last two gaps and all earlier ones in the original box frame.

    python tools/room-last.py sources/corpora
"""
import csv
import difflib
import importlib
import json
from statistics import mean
import random

rail=importlib.import_module("room-rail")
ink=rail.ink
grid=ink.grid


def source(key,coord,locations=False):
    ends,_=ink.rows(key,coord)
    keep={loc for loc,x,y in ends}
    words,boxes=json.loads((rail.frame.base/f"{key}.js").read_text(encoding="utf8"))
    raw=(grid.TEXT/(key+".txt")).read_text(encoding="utf8")
    lines={r["locus"]:grid.words_of(r["body"],False) for r in grid.read_page(key,raw,{}) if r["unit"]=="P"}
    ours=[(loc,j,word) for loc,line in lines.items() for j,word in enumerate(line,1)]
    match=difflib.SequenceMatcher(None,[w for loc,j,w in ours],[words[b[0]][0] for b in boxes],autojunk=False)
    indices={}
    for a,b,n in match.get_matching_blocks():
        for i in range(n):
            loc,j,w=ours[a+i]
            if loc in keep and (loc,j) in coord and coord[loc,j][0]==w:
                indices[loc,j]=b+i
    for loc in sorted(keep):
        parts=[]
        for j in range(1,len(lines[loc])):
            i=indices.get((loc,j))
            gap=None
            if i is not None and indices.get((loc,j+1))==i+1:
                _,x,y,w,h=boxes[i]
                _,u,v,s,t=boxes[i+1]
                if x<u and abs(y+h/2-v-t/2)<=max(h,t):
                    gap=u-x-w
            parts.append(gap)
        if None not in parts[-2:]:
            yield (loc,parts) if locations else parts


def measure(group,page,lines):
    last=[l[-1] for l in lines]
    before=[l[-2] for l in lines]
    earlier=[mean(x for x in l[:-1] if x is not None) for l in lines]
    complete=[l for l in lines if None not in l]
    return [group,page,len(lines),len(complete),sum(x<0 for x in last),last.count(0),
            *[round(mean(x),4) for x in (last,before,earlier)],
            sum(x<y for x,y in zip(last,before)),sum(x==y for x,y in zip(last,before)),
            sum(x>y for x,y in zip(last,before)),
            round(mean(l[-1]-mean(l[:-1]) for l in complete),4) if complete else "-"]


def invented(rng):
    caps,lines=rail.edge.make(rng,0)
    batches={m:[] for m in ("Leave space","Spread evenly","Last gap only")}
    for line,cap in zip(lines,caps):
        widths=list(map(sum,line))
        n=len(line)-1
        if n<2:
            continue
        spare=round(cap*10)-sum(widths)-10*n
        assert spare>=0
        origin=rng.uniform(0,3)
        gaps=[rng.choice((7,10,13)) for _ in range(n)]
        gaps=[g*10*n/sum(gaps) for g in gaps]
        for mode in batches:
            x=origin
            vals=[]
            for j,g in enumerate(gaps):
                x+=widths[j]
                end=3*round(x/3)
                x+=g
                if mode=="Spread evenly":
                    x+=spare/n
                if mode=="Last gap only" and j==n-1:
                    x+=spare
                vals.append(3*round(x/3)-end)
            batches[mode].append(vals)
    return batches


def main():
    keys=ink.selected()
    coord=ink.b.boxes(keys)
    rows=[]
    data=[]
    for k in sorted(keys):
        lines=list(source(k,coord[k]))
        data.extend(lines)
        rows.append(measure("Source",k,lines))
    print(*measure("Source","All",data))
    print("By page",sum(r[6]>r[7] for r in rows),sum(r[6]<r[7] for r in rows))
    rng=random.Random(211)
    controls={}
    for j in range(1,401):
        for mode,lines in invented(rng).items():
            rows.append(measure(mode,j,lines))
            controls.setdefault(mode,[]).extend(lines)
    for mode,lines in controls.items():
        print(*measure(mode,"All",lines))
    with (grid.ROOT/"meaning/room-last.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group page lines complete overlap touch last previous earlier smaller same bigger full".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
