"""Compare line-final shapes with other examples in the same hand.

    python tools/end-photo.py sources/corpora SCRATCH
"""
from collections import defaultdict
import csv
import grid
import importlib
import random

end=importlib.import_module("end-alone")
lb=importlib.import_module("loop-blind")
files,manifest=lb.files,lb.manifest


def sample():
    groups,copies=end.materials()
    boxes={}
    for (loc,i),b in lb.coordinates():
        if loc not in boxes or boxes[loc][0]<i:
            boxes[loc]=(i,b)
    options=defaultdict(list)
    disputed=[]
    for h in "12":
        for loc in end.keys(h,groups,copies["ZL"]):
            if loc not in boxes:
                continue
            p=loc.partition(".")[0]
            readings="".join(c[loc][0][-1] for c in copies.values())
            pair="rs" if set(readings)<=set("rs") else "gm" if set(readings)<=set("gm") else None
            if not pair:
                continue
            i,(word,x,y,z,t)=boxes[loc]
            if word[-1]!=readings[0]:
                continue
            rec=(p,loc,word,i,z-14,round((y+t)/2),readings,h)
            if len(set(readings))==1:
                options[h,pair,readings[0]].append(rec)
            elif loc in {"f43r.2","f45r.8","f56r.16"}:
                disputed.append((rec,pair))
    assert len(disputed)==3
    rng=random.Random(304)
    groups=[]
    for r,pair in disputed:
        group=[r]
        for letter in pair:
            choices=options[r[-1],pair,letter]
            rng.shuffle(choices)
            choices.sort(key=lambda b:(b[0]!=r[0],abs(len(b[2])-len(r[2]))))
            group.extend(choices[:4])
            del choices[:4]
        groups.append((pair,group))
    deck=[(pair,item) for pair,group in groups for item in group]
    deck+=rng.sample(deck,5)
    rng.shuffle(deck)
    return groups,deck


grades="ggmmmgsggggsmrmgmsmgmgmxgsrrmgsr"


def main():
    groups,deck=sample()
    assert len(grades)==len(deck)
    seen=defaultdict(list)
    for i,((pair,r),mark) in enumerate(zip(deck,grades),1):
        assert mark in pair+"x"
        seen[r].append((i,mark))
    rows=[]
    for pair,group in groups:
        for j,r in enumerate(group):
            p,l,w,i,x,y,readings,h=r
            a,b=seen[r][0]
            c,d=seen[r][1] if len(seen[r])>1 else ("-","-")
            rows.append([l,h,x,y,*readings,a,b,c,d])
            print(*rows[-1])
    print("Agreed controls",sum(r[4]==r[5]==r[6]==r[8] for r in rows),len(rows)-3)
    with (grid.ROOT/"meaning/end-photo.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("line hand x y zl it rf card guess repeat again".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
