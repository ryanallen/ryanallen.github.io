"""Measure doubtful gaps with both other readings hidden.

    python tools/gap-doubt.py sources/corpora
"""
from collections import Counter,defaultdict
from math import comb
import csv
import grid
import importlib
import random

lb=importlib.import_module("loop-blind")
gm=importlib.import_module("gap-middle")
gb=lb.gb
files,manifest=gb.files,gb.manifest


def sample():
    old={a[0] for mod in (gm,gb) for h,k,u,v in mod.sample()[0] for a in (u,v)}
    old.update(l.split(".")[0] for l in gb.examples.views)
    coords=dict(lb.coordinates())
    cards=[]
    for r in grid.read_voynich():
        p=r["page"]
        if p not in gb.allowed or p in old or r["unit"]!="P" or r["sequence"]:
            continue
        l=r["locus"]
        for i,w in enumerate(r["body"].split("."),1):
            b=coords.get((l,i))
            if not b or b[0]!=w:
                continue
            for pair in ("l,k","s,o"):
                if pair not in w:
                    continue
                q=w.index(pair)+1
                x,y,z,t=b[1:]
                signs=gb.wc.ink.q.maker.edge.signs
                f=len(signs({"body":w[:q]}))/len(signs({"body":w}))
                cards.append((pair.replace(",",""),(p,l,w,q,round(x+(z-x)*f),round((y+t)/2),i)))
    random.Random(278).shuffle(cards)
    return cards,cards


measured=[20,19,12,17,17,12,22,23,20,13,12,18,18,17,8,22,18,16,20,24,25,19,14,22,4,14]


def reading(raw,word,j):
    terms=grid.words_of(raw,False)
    findings=[]
    target=word.replace(",","")
    for i,t in enumerate(terms):
        merged=""
        cuts=set()
        for w in terms[i:]:
            merged+=w
            if len(merged)>=len(target):
                if merged==target:
                    findings.append("Space" if j in cuts else "Inside")
                break
            cuts.add(len(merged))
    return findings[0] if len(findings)==1 else "Unclear"


def compare(rows,col):
    dist=Counter({0:1})
    for signs in ("lk","so"):
        data=[r for r in rows if r[1]==signs and r[col]!="Unclear"]
        a=sum(r[9]=="Space" for r in data)
        b=sum(r[col]=="Space" for r in data)
        n=len(data)
        d=Counter()
        for hit in range(max(0,a+b-n),min(a,b)+1):
            for total,times in dist.items():
                d[total+n-a-b+2*hit]+=times*comb(b,hit)*comb(n-b,a-hit)
        dist=d
    good=sum(r[9]==r[col] for r in rows)
    print(col,Counter((r[9],r[col]) for r in rows),good,
          sum(n for k,n in dist.items() if k>=good),sum(dist.values()))
    for delta in [-3,0,3]:
        print(delta,sum(("Space" if r[8]>=dict(lk=15,so=19)[r[1]]+delta else "Inside")==r[col] for r in rows))


def main():
    _,cards=sample()
    assert len(cards)==len(measured)
    readers=[{r["locus"]:r["body"] for r in gb.wc.readers.read(f,gb.allowed) if r["unit"]=="P"}
             for f in ("IT2a-n.txt","RF1b-e.txt")]
    rows=[]
    for n,((pair,(p,l,w,q,x,y,i)),g) in enumerate(zip(cards,measured),1):
        j=len(w[:q].replace(",",""))
        call="Space" if g>=dict(lk=15,so=19)[pair] else "Inside"
        rows.append([n,pair,l,i,w,j,x,y,g,call,*[reading(r.get(l,""),w,j) for r in readers]])
    for col in (10,11):
        compare(rows,col)
    print(Counter((r[10],r[11]) for r in rows))
    with (grid.ROOT/"meaning/gap-doubt.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("n pair line pos word place x y gap call it rf".split())
        wr.writerows(rows)


if __name__=="__main__":
    main()
