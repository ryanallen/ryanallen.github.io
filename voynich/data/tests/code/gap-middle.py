"""Test fixed spacing cutoffs in the middle of lines on fresh pages.

    python tools/gap-middle.py sources/corpora
"""
from collections import defaultdict,Counter
import csv
import grid
import importlib
import random

gb=importlib.import_module("gap-blind")
wc=gb.wc
files,manifest=gb.files,gb.manifest


def sample():
    copies=[wc.sample(grid.read_voynich())[0],*[wc.sample(wc.readers.read(f,gb.allowed))[0]
                               for f in ("IT2a-n.txt","RF1b-e.txt")]]
    old={a[0] for h,k,u,v in gb.sample()[0] for a in (u,v)}
    old.update(l.split(".")[0] for l in gb.examples.views)
    groups=defaultdict(lambda:[[],[]])
    for loc,row in copies[0].items():
        p=row["page"]
        hand=row["hand"]
        if p not in gb.allowed or p in old or wc.ink.keys[p]!="B" or hand not in ("2","3"):
            continue
        if not all(loc in c for c in copies):
            continue
        lines=[c[loc]["body"].split(".") for c in copies]
        if len(set(map(len,lines)))!=1:
            continue
        for i in range(1,len(lines[0])-2):
            box=wc.ink.coords[p].get((loc,i+1))
            if not box:
                continue
            w,x,z,y=box
            if not w.isalpha() or not all(t[i]==w for t in lines):
                continue
            letters=wc.ink.q.maker.edge.signs({"body":w})
            for pair in ("so","lk"):
                space=w.endswith(pair[0]) and all(t[i+1].startswith(pair[1]) for t in lines)
                if not space and pair not in w:
                    continue
                if space:
                    j=len(letters)
                    nextbox=wc.ink.coords[p].get((loc,i+2))
                    if not nextbox:
                        continue
                    center=round((z+nextbox[1])/2)
                else:
                    j=len(wc.ink.q.maker.edge.signs({"body":w[:w.index(pair)+1]}))
                    center=round(x+(z-x)*j/len(letters))
                groups[hand,pair][int(space)].append((p,loc,w,j,center,round(y),i+1))
    rng=random.Random(277)
    pairs=[]
    used=set()
    for (hand,kind),(inside,space) in sorted(groups.items()):
        rng.shuffle(space)
        rng.shuffle(inside)
        total=0
        for a in space:
            if a[1] in used or total>=6:
                continue
            eligible=[b for b in inside if b[1]!=a[1] and b[1] not in used]
            if not eligible:
                break
            b=min(eligible,key=lambda t:(t[0]!=a[0],abs(t[3]-a[3])))
            pairs.append((hand,kind,a,b))
            used.update((a[1],b[1]))
            total+=1
    deck=[(kind,item) for _,kind,a,b in pairs for item in (a,b)]
    rng.shuffle(deck)
    return pairs,deck


grades=[55,7,-1,10,4,9,10,24,30,9,29,26,52,-1,27,7,6,26,8,11,29,24,21,48,0,10,10,19,25,9]


def main():
    pairs,deck=sample()
    assert len(deck)==len(grades)
    index={item:(i,g) for i,((pair,item),g) in enumerate(zip(deck,grades),1)}
    out=[]
    for ix,(hand,pair,a,b) in enumerate(pairs,1):
        for item,space in ((a,True),(b,False)):
            i,g=index[item]
            p,l,w,j,x,y,num=item
            guess=g>={"so":19,"lk":15}[pair]
            out.append([ix,hand,pair,i,l,num,w,j,x,y,"Space" if space else "Inside",
                        g if g>=0 else "Unsure","Unsure" if g<0 else "Space" if guess else "Inside",
                        int(g>=0 and space==guess)])
    print(Counter((r[2],r[-4],r[-2]) for r in out))
    print("Correct",sum(r[-1] for r in out))
    for row in out:
        if not row[-1] or row[3]==1:
            print(row)
    print("Independent swaps",Counter((a[-1]+b[-1],a[-2]==b[-2]) for a,b in zip(out[::2],out[1::2])))
    with (grid.ROOT/"meaning/gap-middle.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("match hand kind view line place word after x y actual gap guess right".split())
        wr.writerows(out)


if __name__=="__main__":
    main()
