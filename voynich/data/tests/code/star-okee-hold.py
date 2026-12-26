"""Choose the rule on three sheets, then score it on the fourth."""
from collections import Counter
import csv
import importlib
from math import log2
from random import Random
from statistics import mean

import grid

prior = importlib.import_module("star-okee-minimum")


def predict(train,test,n,k):
    if n==0:
        return 0.
    d,total = Counter(),Counter()
    for source in train.values():
        for x,(a,b) in source.items():
            d[x] += a
            total[x] += a+b
    p = (sum(d.values())+.5)/(sum(total.values())+1)
    score = 0.
    for x,(a,b) in test.items():
        if total[x]>=n:
            q = (d[x]+k*p)/(total[x]+k)
            score += a*log2(q/p)+b*log2((1-q)/(1-p))
    return score


def score(data):
    settings,bits,sizes = [],[],[]
    fixed = 0.
    for s,test in sorted(data.items()):
        train = {k:v for k,v in data.items() if s!=k and k[0]==s[0]}
        assert s not in train and len(train)==3
        choices = prior.test(train)
        n,k = max(choices,key=lambda r:(r[-1],-r[0],-r[1]))[:2]
        settings.append(f"{n}/{k}" if n else "Section")
        bits.append(predict(train,test,n,k))
        sizes.append(sum(map(sum,test.values())))
        fixed += predict(train,test,1,5)
    per = [a/b for a,b in zip(bits,sizes,strict=True)]
    return fixed/sum(sizes),[sum(sizes),sum(x>0 for x in bits),settings.count("Section"),
            *[round(x,9) for x in (sum(bits)/sum(sizes),mean(per),*per)],*settings]


def rows():
    check = {(r["rule"],int(r["seed"]),r["omit"]):float(r["gain"])
             for r in grid.read_tsv(grid.ROOT/"meaning/star-okee-predict.tsv")}
    rng = Random(757)
    def one(rule,seed,drop,data):
        fixed,values = score(data)
        assert abs(fixed-check[rule,seed,drop])<1e-9
        return [rule,seed,drop,*values]
    for drop in ("-","okee"):
        for (rule,seed),book in prior.old.samples().items():
            data = {k:{x:v for x,v in table.items() if x!=drop} for k,table in book.items()}
            yield one(rule,seed,drop,data)
            if not seed:
                for i in range(1,1000):
                    yield one("Mixed",i,drop,prior.old.shuffled(data,rng))


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-hold.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        keys = "m1 m2 m4 m5 t1 t2 t5 t6".split()
        wr.writerow(["rule","seed","omit","words","better","base","gain","equal",*keys,*["pick"+x for x in keys]])
        wr.writerows(data)
    print(len(data))
    for omit in ("-","okee"):
        ref = next(r for r in data if r[0]=="Book" and r[2]==omit)
        print(ref)
        for rule in ("Usual","Both","Mixed"):
            use = [r for r in data if r[0]==rule and r[2]==omit]
            print(rule,len(use),[sum(r[i]>=ref[i] for r in use) for i in (4,6,7)])
