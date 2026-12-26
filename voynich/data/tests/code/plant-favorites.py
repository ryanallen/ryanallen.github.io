"""Count excess pairs from the most repeated strings and the most frequent word."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import itertools
import random

import grid
import numpy as np

ten = importlib.import_module("plant-ten-signs")
longer = ten.longer


def measure(lines,word):
    starts = defaultdict(list)
    for sheet,line in lines:
        for i in range(len(line)-9):
            starts[line[i:i+10]].append((sheet,line,i))
    passages = Counter()
    common = 0
    for key,sites in starts.items():
        if len({s for s,_,_ in sites})<2:
            continue
        common += 1
        for (s,a,i),(t,b,j) in itertools.combinations(sites,2):
            if s==t or (i and j and a[i-1]==b[j-1]):
                continue
            n = 10
            while i+n<len(a) and j+n<len(b) and a[i+n]==b[j+n]:
                n += 1
            passages[a[i:i+n]] += 1
    ranking = sorted(passages, key=lambda k:(-passages[k],k))
    def remove(spelling):
        u = tuple(longer.signs(spelling))
        return sum(n for k,n in passages.items()
                   if not any(k[i:i+len(u)]==u for i in range(len(k)-len(u)+1)))
    total = sum(passages.values())
    return [sum(map(len,starts.values())),common,len(passages),total,total-len(passages),
            "".join(ranking[0]),passages[ranking[0]],total-passages[ranking[0]],
            sum(passages[k] for k in ranking[5:]),word,remove(word),remove("daiin")]


def rows():
    t,w,_ = longer.direction.ends.visitor.context()
    key,space,parts,base = next(ten.shifts.sources())
    assert (key,space)==("ZL","Closed")
    pages = {line:p[0] for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True)
             for n,_,_,g,line in ls if not g}
    keys = {(line,i):(pages[line],line,i) for _,slots in parts for line,i in slots}
    def join(words):
        return [(s,tuple(u for k in slots for u in longer.signs(words[k]))) for s,slots in parts]
    ref = join(base)
    old = {(r["test"],int(r["seed"]),r["side"],r["text"]):[int(r[k]) for k in ("places","ten","passages","pairs")]
           for r in grid.read_tsv(grid.ROOT/"meaning/plant-equal-signs.tsv")}
    def frequent(words):
        c = Counter(words[k] for _,a in parts for k in a)
        return min(c,key=lambda k:(-c[k],k))
    def record(name,seed,side,text,lines,word):
        result = measure(lines,word)
        assert result[:4]==old[name,seed,side,text]
        return [name,seed,side,text,*result]
    main = frequent(base)
    yield record("Full",0,"Both","Book",ref,main)
    def trial(job):
        name,seed = job
        if name=="More":
            fake = longer.direction.ends.warm.generate(dict(t,on=True),seed,"More",w,longer.code)
            words = {k:fake[v] for k,v in keys.items()}
        else:
            words = base.copy()
            rng = random.Random(seed)
            for _,line in parts:
                bag = [words[k] for k in line]
                rng.shuffle(bag)
                words.update(zip(line,bag,strict=True))
        other = join(words)
        top = frequent(words)
        out = []
        for side in ("Start","End"):
            a,b = [],[]
            for (s,x),(t2,y) in zip(ref,other,strict=True):
                assert s==t2
                n = min(len(x),len(y))
                assert n>0
                a.append((s,x[:n] if side=="Start" else x[-n:]))
                b.append((s,y[:n] if side=="Start" else y[-n:]))
            out.append(record(name,seed,side,"Book",a,main))
            out.append(record(name,seed,side,name,b,top))
        return out
    jobs = [("Mixed",j) for j in range(669001,669020)]+[("More",669000+100*j) for j in range(16)]
    with ThreadPoolExecutor(3) as pool:
        for group in pool.map(trial,jobs):
            yield from group


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-favorites.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("test seed side text places ten passages pairs excess favorite copies minusone minusfive word minusword minusdaiin".split())
        wr.writerows(data)
    print(data[0],Counter(r[13] for r in data),Counter(r[9] for r in data if r[3]=='More').most_common(6))
    for rule,side in itertools.product(("Mixed","More"),("Start","End")):
        a,b = (np.array([[r[i] for i in (6,7,8,10,11,12,14,15)] for r in data if r[0]==rule and r[2]==side and r[3]==name])
               for name in ("Book",rule))
        print(rule,side,a.mean(0).round(3),b.mean(0).round(3),np.sum(a>b,axis=0),np.sum(a==b,axis=0))
