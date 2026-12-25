"""How often can a change of final letter create a pair with different endings?

    python tools/rs-noise.py sources/corpora

Apply observed disagreements as hypothetical independent flips on controls.
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from math import comb
import random

rs=importlib.import_module("rs-places")
stack=importlib.import_module("stack-check")


def rates(slots):
    freq=Counter((p,a[:-1]) for p,k,i,h,a,b,c in slots)
    for repeat in (False,True):
        each=[]
        for letter in "rs":
            data=[(a,b,c) for p,k,i,h,a,b,c in slots if (freq[p,a[:-1]]>1)==repeat and a[-1]==letter]
            each.append([len(data),sum(a!=b==c for a,b,c in data),sum(a!=b or a!=c for a,b,c in data)])
        print("Repeated",repeat,each)
        if repeat:
            return each


def texts(slots):
    data=defaultdict(list)
    for p,k,i,h,a,b,c in slots:
        data[p].append((a,b,c))
    for j,name in enumerate(("Zandbergen and Landini","Takahashi","Reference")):
        yield name,[[ws[j] for ws in page] for page in data.values()]
    groups=defaultdict(list)
    for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        name,pages=stack.german(path,True)
        if len(pages)>=10:
            for page in pages:
                groups[" ".join(name.split()[:2])].append([w for row in page for w in row if len(w)>1 and w[-1] in "rs"])
    for name,pages in groups.items():
        yield name,pages
    rng=random.Random(241)
    for mode in ("One ending","Mixed endings"):
        pages=[]
        for page in data.values():
            endings=[a[-1] for a,b,c in page]
            rng.shuffle(endings)
            choice={}
            words=[]
            for (a,b,c),letter in zip(page,endings):
                if mode=="One ending":
                    letter=choice.setdefault(a[:-1],letter)
                words.append(a[:-1]+letter)
            pages.append(words)
        yield mode,pages


def pair_counts(page):
    stems=defaultdict(Counter)
    for word in page:
        stems[word[:-1]][word[-1]]+=1
    same_r=same_s=mixed=0
    for c in stems.values():
        same_r+=comb(c["r"],2)
        same_s+=comb(c["s"],2)
        mixed+=c["s"]*c["r"]
    return same_r,same_s,mixed


def main():
    slots=list(rs.locations())
    rateset=rates(slots)
    assert rateset==[[514,0,2],[27,1,4]]
    assert pair_counts(["ar","ar","as","os","os"])==(1,1,2)
    rows=[]
    for index,(name,pages) in enumerate(texts(slots)):
        counts=list(map(pair_counts,pages))
        rr,ss,mixed=map(sum,zip(*counts))
        total=rr+ss+mixed
        for j,case in enumerate(("As written","Both differ","Either differs")):
            if index<3 and j:
                continue
            a,b=[v[j]/v[0] if j else 0 for v in rateset]
            created=rr*2*a*(1-a)+ss*2*b*(1-b)
            lost=mixed*(a*(1-b)+b*(1-a))
            expected=mixed+created-lost
            rows.append([name,case,sum(sum(v)>0 for v in counts),rr,ss,mixed,total,
                         round(created,5),round(lost,5),round(expected,5),round(100*expected/total,4)])
            print(*rows[-1])
    assert len(set(r[6] for r in rows[:3]))==1
    with (grid.ROOT/"meaning/rs-noise.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book rule pages rr ss mixed all created lost expected percent".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
