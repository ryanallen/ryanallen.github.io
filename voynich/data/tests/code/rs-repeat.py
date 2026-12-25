"""Condition fixed endings on both page totals and a total among repeats.

    python tools/rs-repeat.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from itertools import product
from math import comb
import numpy as np

fixed=importlib.import_module("rs-fixed")
trials=10000


def options(words):
    freq=Counter(w[:-1] for w in words)
    singles=sum(n==1 for n in freq.values())
    groups=sorted((w,n) for w,n in freq.items() if n>1)
    sizes=np.array([n for w,n in groups],dtype=int)
    total=sum(w[-1]=="s" for w in words)
    actual=np.array([words.count(w+"s") for w,n in groups],dtype=int)
    ways=[]
    for bits in product((0,1),repeat=len(groups)):
        hits=sum(n*b for n,b in zip(sizes,bits))
        if 0<=total-hits<=singles:
            ways.append((bits,hits,comb(singles,total-int(hits))))
    assert ways
    return groups,sizes,actual,ways


def main():
    pages=defaultdict(list)
    for p,k,i,h,a,b,c in fixed.noise.rs.locations():
        pages[p].append(a)
    rng=np.random.default_rng(334)
    sizes,actual,blocks=[],[],[]
    impossible=[]
    for p,words in sorted(pages.items()):
        groups,sz,a,ways=options(words)
        if not groups:
            continue
        if sum(a) not in {r[1] for r in ways}:
            impossible.append(p)
        sizes.extend(sz)
        actual.extend(a)
        patterns,counts,weight=map(np.array,zip(*ways))
        blocks.append((patterns,counts,weight/weight.sum()))
    print("Impossible",len(impossible),impossible)
    sizes=np.array(sizes)
    actual=np.array(actual)
    target=actual.sum()
    assert target==27 and sizes.sum()==541
    keep=[]
    found=books=mean_count=0
    while found<trials:
        n=20000
        indices=[rng.choice(len(w),size=n,p=w) if len(w)>1 else np.zeros(n,dtype=int) for _,_,w in blocks]
        totals=sum(count[i] for (_,count,w),i in zip(blocks,indices))
        means=totals==target
        keep.append(np.concatenate([patterns[i[means]] for (patterns,c,w),i in zip(blocks,indices)],axis=1))
        found+=int(means.sum())
        books+=n
        mean_count+=int(totals.sum())
    flags=np.concatenate(keep)[:trials].astype(bool)
    assert np.all(flags@sizes==target)
    print("Drew",books,mean_count/books,found)
    rows=[]
    for factor in (1,2,3):
        flip=rng.binomial(sizes,np.where(flags,4/27,2/514)*factor)
        scores=flip*(sizes-flip)
        for label,part in (("All",sizes>=2),("Twice",sizes==2),("More",sizes>2)):
            aim=int(sum((actual*(sizes-actual))[part]))
            result=scores[:,part].sum(axis=1)
            lo,med,hi=np.quantile(result,[.025,.5,.975],method="inverted_cdf")
            row=[factor,label,int(sum(part)),sum(comb(int(n),2) for n in sizes[part]),aim,trials,
                 round(result.mean(),4),lo,med,hi,int(sum(result>=aim))]
            rows.append(row)
            print(*row)
    with (grid.ROOT/"meaning/rs-repeat.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("factor kind groups pairs aim trials average low middle high reached".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
