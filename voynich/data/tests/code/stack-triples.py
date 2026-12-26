"""Pick the different penultimate sign in groups of three on the same page.

    python tools/stack-triples.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from itertools import combinations
import json
import random
from math import comb

boxes=importlib.import_module("stack-boxes")
reader=importlib.import_module("labels-readers")


def candidates():
    meta=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
    valid={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"
           and r["page"] in reader.t.DEV and r["hand"] in ("2","3") and r["currier"]=="B"
           and r["page"]!="f111v"}
    pages={p for p in valid if [r["page"] for r in meta if p in r["images"].split(";")]==[p]
           and any(r["page"]==p and r["images"]==p for r in meta)}
    pos=boxes.boxes(pages)

    def words(rows):
        return {r["locus"]:grid.words_of(r["body"],False) for r in rows if r["page"] in pages
                and r["unit"]=="P" and not r["sequence"]}
    z=words(grid.read_voynich())
    t=words(reader.read("IT2a-n.txt",pages))
    rf=words(reader.read("RF1b-e.txt",pages))
    pool=defaultdict(list)
    for l in sorted(set(z)&set(t)&set(rf)):
        p=l.split(".")[0]
        if not len(z[l])==len(t[l])==len(rf[l]):
            continue
        for j,(w,v,u) in enumerate(zip(z[l],t[l],rf[l]),1):
            if w not in ("chedy","shedy") or w!=v or u.replace("@152","d")!=w:
                continue
            box=pos[p].get((l,j))
            if box and box[0]==w:
                pool[p,w].append((p,l,j,w,u,round(box[2]-0.35*(box[2]-box[1])),round(box[3])))
    data=defaultdict(list)
    for (p,w),g in sorted(pool.items()):
        for triple in combinations(g,3):
            if len({r[1] for r in triple})==3 and len({r[4] for r in triple})==2:
                data[p].append(triple)
    return data


def deck():
    rng=random.Random(420)
    items=[rng.choice(g) for p,g in sorted(candidates().items())]
    items+=rng.sample(items,min(5,len(items)))
    rng.shuffle(items)
    deck=[]
    for t in items:
        order=rng.sample(t,3)
        if any(row==order for row in deck):
            order=order[1:]+order[:1]
        deck.append(order)
    return deck


def paths(data):
    result={}
    items=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
    for p in sorted({row[0] for triple in data for row in triple}):
        path,=list((grid.ROOT/"sources/yale/pages").glob("*-"+p+".jpg"))
        item=items[int(path.name[:3])-1]
        assert path.name[4:]==p+".jpg" and item["label"]["none"]==[p[1:]]
        result[p]=path
    return result


def main():
    data=deck()
    marks="accxcccbbxbcbabaaabbaxbacb"
    assert len(data)==len(marks)
    rows=[]
    scored={}
    for i,(g,m) in enumerate(zip(data,marks),1):
        forms=Counter(v[4] for v in g)
        odd=next(j for j,row in enumerate(g) if forms[row[4]]==1)
        p=g[0][0]
        chosen=None if m=="x" else g["abc".index(m)]
        result="Skip" if chosen is None else "Hit" if chosen==g[odd] else "Miss"
        if p in scored:
            print("Repeat",i,chosen==scored[p][1])
        repeat=p in scored
        scored.setdefault(p,(result,chosen))
        for j,(p,l,n,w,u,x,y) in enumerate(g):
            rows.append([i,"ABC"[j],p,l,n,w,u,x,y,m.upper(),"ABC"[odd],result,"Yes" if repeat else "No"])
        print(i,p,m,"abc"[odd],result)
    counts=Counter(v[0] for v in scored.values())
    print(counts)
    h=counts["Hit"]
    for n in (h+counts["Miss"],len(scored)):
        at_least=sum(comb(n,i)*2**(n-i) for i in range(h,n+1))
        print(h,n,at_least,3**n,at_least/3**n)
    with (grid.ROOT/"meaning/stack-triples.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("row place page line n word reference x y pick answer result repeat".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
