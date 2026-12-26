"""Compare loops before l in words read the same way by three transcriptions.

    python tools/labels-before-l.py sources/corpora
"""
import csv
import grid
import importlib
import json
from collections import defaultdict
import random
import re

copies=importlib.import_module("room-copies")
boxes=importlib.import_module("stack-boxes")


def locations():
    listed=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    pages={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"
           and r["hand"]=="2" and r["page"]!="f84v" and r["page"] in copies.readers.t.DEV}
    single={p for p in pages if [r["page"] for r in listed if p in r["images"].split(";")]==[p]
            and any(r["page"]==p and r["images"]==p for r in listed)}
    coord=boxes.boxes(single)
    alltext=copies.copies(single)
    samples=defaultdict(lambda:defaultdict(list))
    for l,body in sorted(alltext[0].items()):
        p=l.split(".")[0]
        lines=[grid.words_of(t.get(l,""),False) for t in alltext]
        for i,w in enumerate(lines[0]):
            if not re.fullmatch("[a-z][ao]l",w) or not all(len(row)>i and row[i]==w for row in lines):
                continue
            b=coord[p].get((l,i+1))
            if b and b[0]==w:
                samples[p,w[0]][w[1]].append((p,l,i+1,w,round((b[1]+b[2])/2),round(b[3])))
    return samples


def choose():
    rng=random.Random(352)
    data=locations()
    sample=[]
    for key,v in sorted(data.items()):
        n=min(len(v["a"]),len(v["o"]))
        for a,b in zip(rng.sample(v["a"],n),rng.sample(v["o"],n)):
            pair=len(sample)//2+1
            sample.extend([(pair,*a),(pair,*b)])
    assert len(sample)==26
    rng.shuffle(sample)
    return sample


def paths():
    result={}
    items=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
    for p in sorted({r[1] for r in choose()}):
        path,=list((grid.ROOT/"sources/yale/pages").glob("*-"+p+".jpg"))
        item=items[int(path.name[:3])-1]
        assert path.name[4:]==p+".jpg" and item["label"]["none"]==[p[1:]]
        result[p]=path
    return result


def deck():
    offsets=[[-17,2],[3,10],[55,8],[7,5],[10,7],[14,8],[13,0],[6,6],[27,3],[13,7],[4,5],[13,3],[6,10],[2,0],[10,1],[6,5],[4,4],[10,4],[0,5],[0,5],[9,3],[1,3],[8,13],[6,5],[20,15],[12,12]]
    cases=[(k,p,l,j,w,x+a,y+b) for (k,p,l,j,w,x,y),(a,b) in zip(choose(),offsets)]
    rng=random.Random(1352)
    cases+=rng.sample(cases,6)
    rng.shuffle(cases)
    return cases


def main():
    files=paths()
    readings="aaaooxaooaoxaaoooaaoxoaoaooaaaaa"
    cards=deck()
    assert len(cards)==len(readings)==32
    votes=defaultdict(list)
    for i,(card,r) in enumerate(zip(cards,readings),1):
        votes[card].append((i,r))
    assert len(votes)==26
    rows=[]
    pairs=defaultdict(list)
    for (pair,p,l,j,w,x,y),v in sorted(votes.items()):
        pairs[pair].append((w[1],v[0][1]))
        rows.append([pair,l,j,w,files[p].name,x,y," / ".join(str(i) for i,r in v),
                     " / ".join(r for i,r in v),int(w[1]==v[0][1])])
    scores=[]
    for k in range(1<<13):
        score=0
        for pair,items in pairs.items():
            for w,r in items:
                if r!="x":
                    score+=int((w==r)!=bool(k&(1<<(pair-1))))
        scores.append(score)
    print("correct",scores[0],"high",sum(v>=scores[0] for v in scores),len(scores))
    print("stable",sum(len(v)==2 and v[0][1]==v[1][1] for v in votes.values()))
    for letter in "ao":
        print(letter,[sum(w==letter and r==v for p in pairs.values() for w,r in p) for v in "aox"])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/labels-before-l.tsv").open("w",encoding="utf8",newline="") as f:
        out=csv.writer(f,delimiter="\t",lineterminator="\n")
        out.writerow("pair line number word scan x y views grades right".split())
        out.writerows(rows)


if __name__=="__main__":
    main()
