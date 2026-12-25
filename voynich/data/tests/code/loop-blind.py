"""Read left loops without displaying the transcriptions.

    python tools/loop-blind.py sources/corpora
"""
import csv
import importlib
import mmap
import random
import re
import grid

gb=importlib.import_module("gap-blind")
ls=importlib.import_module("loop-same")
files,manifest=gb.files,gb.manifest


def coordinates():
    pattern=rb"(?m)^(?:"+b"|".join(re.escape(p.encode()) for p in sorted(gb.allowed))+rb")\t[^\r\n]*"
    with (grid.ROOT/"glyphs/boxes.tsv").open("rb") as f:
        with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as src:
            for m in re.finditer(pattern,src):
                p,l,i,w,other,x,y,z,t,ratio,fit=m[0].decode().split("\t")
                if fit[:1].isdigit() and int(z)>int(x) and int(t)>int(y):
                    yield (l,int(i)),(w,int(x),int(y),int(z),int(t))


def sample():
    boxes=dict(coordinates())
    controls=[]
    cases=[]
    for l,i,j,u,v,w,ok in ls.sample():
        if v!=w or u not in "tk" or v not in "tk" or (l,i) not in boxes:
            continue
        word,x,y,z,t=boxes[l,i]
        if word[j-1]!=u or sum(q in "tkpf" for q in word)!=1:
            continue
        p=l.split(".")[0]
        spelling=gb.wc.ink.q.maker.edge.signs({"body":word})
        index=next(n for n,s in enumerate(spelling) if u in s)
        cx=round(x+(index+.5)*(z-x)/len(spelling))
        item=(p,l,word,j,cx,y+17,i,u,v,word[j-2:j-1] if j>1 else "^",word[j:j+1])
        if u!=v:
            cases.append(item)
        else:
            controls.append(item)
    pairs=[]
    for a in cases:
        group=[a]
        for letter in "tk":
            same=[b for b in controls if b[0]==a[0] and b[7]==letter]
            if not same:
                break
            b=min(same,key=lambda b:(b[-2:]!=a[-2:],b[-2]!=a[-2],b[-1]!=a[-1],
                                    abs(a[3]-b[3]),abs(a[5]-b[5])))
            controls.remove(b)
            group.append(b)
        if len(group)==3:
            pairs.append(group)
    rng=random.Random(276)
    deck=[("loop",item) for group in pairs for item in group]
    deck+=rng.sample(deck,6)
    rng.shuffle(deck)
    return pairs,deck


grades="nnnnnyyyynnxxyynnyyyynnnynxnnyxyynnnyxn"


def main():
    groups,deck=sample()
    assert len(grades)==len(deck)
    decisions={}
    for (_,item),grade in zip(deck,grades):
        decisions.setdefault(item,[]).append(grade)
    assert len(decisions)==3*len(groups)
    rows=[]
    for ix,group in enumerate(groups,1):
        for p,l,w,j,x,y,i,u,v,a,b in group:
            choices=decisions[p,l,w,j,x,y,i,u,v,a,b]
            verdict={"x":"Unsure","y":"Loop","n":"No loop"}
            rows.append([ix,l,i,j,w,u,v,x,y,verdict[choices[0]],
                         verdict[choices[1]] if len(choices)>1 else "Once"])
    from collections import Counter
    print(Counter((r[5],r[6],r[9]) for r in rows))
    print("Twice",[(r[9],r[10]) for r in rows if r[10]!="Once"])
    print(*rows[::3],sep="\n")
    with (grid.ROOT/"meaning/loop-blind.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("group line word position spelling zl others x y call again".split())
        wr.writerows(rows)


if __name__=="__main__":
    main()
