"""Find the original line break out of two locations in a fake paragraph.

    python tools/maker-blind.py sources/corpora SCRATCH

Use the ordinary books from maker-split.py on odd working leaves.
"""
from collections import Counter,defaultdict
import csv
from fractions import Fraction
import grid
import importlib
from pathlib import Path
import random
import sys

breaks=importlib.import_module("maker-breaks")
seeds=range(18400,18412)
modes=["Writer","Random old","Both random"]
methods=["Last","First","Separate","Pair","Pair divided by separate"]


def places(cuts,other,pairs):
    groups=defaultdict(list)
    last=0
    for pos in sorted(cuts):
        if pos not in other:
            groups[pos-last].append((pos,pairs[pos]))
        last=pos
    return groups


def choose(pairs,old,new,rng):
    a=places(old,new,pairs)
    b=places(new,old,pairs)
    for size in sorted(a.keys()&b.keys()):
        rng.shuffle(a[size])
        rng.shuffle(b[size])
        for (i,t),(j,u) in zip(a[size],b[size]):
            assert i!=j and i in old-new and j in new-old
            yield t,u


def matches(paragraphs,seed,pct):
    rng=random.Random(260000+seed)
    out={mode:[] for mode in modes}
    counts=Counter()
    for para in paragraphs:
        if len(para)<2:
            continue
        pairs={}
        old=set()
        new=set()
        for i,(pair,o,n) in enumerate(breaks.sample(para,pct),1):
            pairs[i]=pair
            if o:
                old.add(i)
            if n:
                new.add(i)
        counts["Removed"]+=len(old-new)
        counts["Introduced"]+=len(new-old)
        randomold=set(rng.sample(range(1,len(pairs)+1),len(old)))
        randomnew=set(rng.sample(range(1,len(pairs)+1),len(new)))
        for mode,a,b in zip(modes,[old,randomold,randomold],[new,new,randomnew]):
            out[mode].extend(choose(pairs,a,b,rng))
    return out,counts


def count(items):
    return Counter((side,i,k) for item in items for side,pair in enumerate(item)
                   for i,k in enumerate([*pair,pair]))


def odds(c,pair):
    a,b,joint=[Fraction(c[0,i,k]+1,c[1,i,k]+1) for i,k in enumerate([*pair,pair])]
    return a,b,a*b,joint,joint/(a*b)


def test(seed,pct,training,mode,c,items):
    wins=Counter()
    ties=Counter()
    for t,u in items:
        for key,x,y in zip(methods,odds(c,t),odds(c,u)):
            wins[key]+=x>y
            ties[key]+=x==y
    for key in methods:
        n=len(items)
        yield [seed,pct,training,mode,key,n,wins[key],ties[key],n-wins[key]-ties[key],
               round(100*(wins[key]+ties[key]/2)/n,3) if n else "None"]


def report(rows):
    for mode in modes:
        for tr in dict.fromkeys(["Writer",mode]):
            for pct in [100,90,80]:
                totals=[]
                for method in methods:
                    part=[r for r in rows if r[1:5]==[pct,tr,mode,method]]
                    n=sum(r[5] for r in part)
                    avg=sum(r[6]+r[7]/2 for r in part)/n
                    totals.append((round(100*avg,2),sum(r[6]>r[8] for r in part)))
                print(tr,mode,pct,n,*totals)


def main():
    folder=Path(sys.argv[2])
    reference={(int(r["seed"]),int(r["width"]),r["kind"]):int(r["count"])
               for r in grid.read_tsv(grid.ROOT/"meaning/maker-breaks.tsv")}
    source={s:list(breaks.paragraphs(breaks.wrap.spread.split.filename(folder,"Usual",s))) for s in seeds}
    rows=[]
    for pct in [100,90,80]:
        data={}
        for seed in seeds:
            data[seed],totals=matches(source[seed],seed,pct)
            assert all(totals[k]==reference[seed,pct,k] for k in ("Removed","Introduced"))
        for mode in modes:
            for tr in dict.fromkeys(["Writer",mode]):
                parts={s:count(data[s][tr]) for s in seeds}
                allbooks=sum(parts.values(),Counter())
                for s in seeds:
                    train=allbooks-parts[s]
                    rows.extend(test(s,pct,tr,mode,train,data[s][mode]))
    report(rows)
    with (grid.ROOT/"meaning/maker-blind.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("seed width training kind score pairs right ties wrong accuracy".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
