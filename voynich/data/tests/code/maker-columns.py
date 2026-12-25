"""Compare the old line breaks in German books, plant pages and nonsense.

    python tools/maker-columns.py sources/corpora SCRATCH
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from pathlib import Path
import random
import re
from statistics import median
import sys

blind=importlib.import_module("maker-blind")
stack=importlib.import_module("stack-check")
fresh=importlib.import_module("joins-fresh")
jp=fresh.jp


def plants(source,hand):
    pages=defaultdict(list)
    for r in source:
        k=r["page"]
        if k in jp.plants and jp.both.meta[k][0]==hand and r["unit"]=="P" and not r["sequence"]:
            words=grid.words_of(r["body"],False)
            if words:
                pages[k].append(words)
    keys=sorted(pages,key=lambda p:(int(re.match(r"f(\d+)",p)[1]),p))
    return {p:pages[p] for p in keys if 8<=len(pages[p])<=60}


def samples(folder):
    for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        title,pages=stack.german(path,True)
        if len(pages)>=10:
            yield title.rsplit(" ",1)[0],path.stem,[[row for row in page if row] for page in pages[:68]]
    original=list(grid.read_voynich())
    ids={}
    for h in "12":
        pages=plants(original,h)
        ids[h]=list(pages)[:68]
        yield "Plant hand "+h,"ZL",[pages[p] for p in ids[h]]
    for s in fresh.seeds:
        source=list(jp.both.made(fresh.book(folder,s)))
        for h in "12":
            pages=plants(source,h)
            assert all(p in pages for p in ids[h])
            yield "Fake hand "+h,str(s),[pages[p] for p in ids[h]]


def layout(page,mix,rng):
    words=sum(page,[])
    if mix:
        rng.shuffle(words)
    old=set()
    limit=start=0
    for line in page:
        stop=start+len(line)
        limit=max(limit,sum(len(w)+1 for w in words[start:stop]))
        old.add(stop)
        start=stop
    old.remove(len(words))
    used=0
    new=set()
    for j,w in enumerate(words):
        if used+len(w)+1>limit:
            new.add(j)
            used=0
        used+=len(w)+1
    pairs={i:i if a.isalpha() and b.isalpha() else None
           for i,(a,b) in enumerate(zip(words,words[1:]),1)}
    return words,pairs,old,new


def trials(page,mix,rng):
    if len(page)<2:
        return []
    words,pairs,old,new=layout(page,mix,rng)
    def letters(i):
        return words[i-1][-1],words[i][0]
    return [(letters(a),letters(b)) for a,b in blind.choose(pairs,old,new,rng) if a and b]


def check(pages,mix,seed):
    rng=random.Random(seed)
    halves=[[],[]]
    for i,page in enumerate(pages):
        halves[i%2].extend(trials(page,mix,rng))
    scores=Counter()
    for i in (0,1):
        learn=blind.count(halves[1-i])
        for a,b in halves[i]:
            for method,x,y in zip(blind.methods,blind.odds(learn,a),blind.odds(learn,b)):
                scores[method]+=(x>y)+.5*(x==y)
    n=sum(map(len,halves))
    return [*map(len,halves),n,*[round(100*scores[k]/n,4) if n else "None" for k in blind.methods[:4]]]


def main():
    rows=[]
    for index,(group,book,pages) in enumerate(samples(Path(sys.argv[2]))):
        for mix in (False,True):
            row=[group,book,"Mixed" if mix else "Original",len(pages),*check(pages,mix,299+index)]
            rows.append(row)
            if book=="ZL":
                print(*row)
    for group in sorted(set(r[0] for r in rows)):
        for mode in ("Original","Mixed"):
            items=[r for r in rows if r[0]==group and r[2]==mode and r[6]]
            print(group,mode,len(items),sum(r[6] for r in items),
                  [round(median(r[j] for r in items),2) for j in range(6,11)],
                  sum(r[-1]>50 for r in items))
    for h in "12":
        real=next(r for r in rows if r[:3]==["Plant hand "+h,"ZL","Original"])
        print(h,sum(r[-1]>=real[-1] for r in rows if r[0]=="Fake hand "+h and r[2]=="Original" and r[6]))
    with (grid.ROOT/"meaning/maker-columns.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text book order pages first second cases last start separate pair".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
