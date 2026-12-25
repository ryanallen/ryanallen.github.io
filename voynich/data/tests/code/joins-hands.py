"""Do the same word endings and beginnings meet across the break in a second hand?

    python tools/joins-hands.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import importlib
import random
import numpy as np
import grid

stack=importlib.import_module("stack-check")


def links(page,across):
    if across:
        return [(l[-1][-1],r[0][0]) for l,r in zip(page,page[1:]) if l and r]
    return [(a[-1],b[0]) for line in page for a,b in zip(line,line[1:])]


def choose(pages):
    seen,luck=Counter(),Counter()
    for page in pages:
        joins=links(page,False)
        seen.update(joins)
        if not joins:
            continue
        x,y=map(Counter,zip(*joins))
        for a,m in x.items():
            for b,n in y.items():
                luck[a,b]+=m*n/len(joins)
    return {k:(1 if seen[k]>=1.5*v else -1) for k,v in luck.items()
            if v>=5 and (seen[k]>=1.5*v or seen[k]<.5*v)}


def test(rules,pages,across,rng):
    letters=sorted({z for pair in rules for z in pair})
    ix={v:i+1 for i,v in enumerate(letters)}
    score=np.zeros((len(ix)+1,)*2,dtype=int)
    for (a,b),v in rules.items():
        score[ix[a],ix[b]]=v
    results=np.zeros(1001,dtype=int)
    n=hits=0
    for page in pages:
        pairs=links(page,across)
        if not pairs:
            continue
        a,b=np.array([(ix.get(x,0),ix.get(y,0)) for x,y in pairs]).T
        hits+=sum(abs(score[a,b]))
        n+=len(a)
        results[0]+=score[a,b].sum()
        for i in range(1,1001,100):
            mixed=rng.permuted(np.tile(b,(100,1)),axis=1)
            results[i:i+100]+=score[a,mixed].sum(axis=1)
    delta=100*(results[0]-np.mean(results[1:]))/n
    return n,hits,round(delta,3),sum(results[1:]>=results[0])


def fake(label):
    rng=random.Random(174)
    pick=lambda:rng.choice("abcdefgh")
    pages=[]
    for _ in range(40):
        page=[]
        last=None
        for j in range(18):
            line=[]
            for i in range(9):
                first=pick()
                if last and (i or label=="Keep going") and label!="Random" and rng.random()<.35:
                    first=last
                if not i and label=="Fixed opening":
                    first="a"
                last=pick()
                line.append(first+pick()+last)
            page.append(line)
        pages.append(page)
    return pages


def groups():
    plants=defaultdict(lambda:defaultdict(list))
    for r in grid.read_voynich():
        if r["section"]=="H" and r["unit"]=="P" and not r["sequence"]:
            plants[r["hand"]][r["page"]].append(grid.words_of(r["body"],False))
    for a,b in [("1","2"),("2","1")]:
        yield "Plants "+a+" to "+b,list(plants[a].values()),list(plants[b].values())
    for label in ("Random","Fixed opening","Start over","Keep going"):
        pages=fake(label)
        yield label,pages[::2],pages[1::2]
    for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        name,pages=stack.german(path,True)
        if len(pages)>=10:
            yield name,pages[:40:2],pages[1:40:2]


def main():
    rng=np.random.default_rng(174)
    rows=[]
    for name,source,target in groups():
        rules=choose(source)
        if name.startswith("Plants"):
            print(name,sorted(("".join(k),v) for k,v in rules.items()))
        rows.append([name,len(rules),*test(rules,target,False,rng),*test(rules,target,True,rng)])
    print(*rows[:6],sep="\n")
    for kind in ("German prose","German verse"):
        part=[r for r in rows if r[0].startswith(kind)]
        print(kind,len(part),sum(r[5]<50 for r in part),sum(r[9]<50 for r in part),
              sum(r[4]>r[8] for r in part),sum(r[1]==0 for r in part))
    with (grid.ROOT/"meaning/joins-hands.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text rules inside hit delta high across used change large".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
