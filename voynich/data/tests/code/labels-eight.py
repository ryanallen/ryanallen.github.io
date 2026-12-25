"""Keep eight counts together in all deals of the same label piles.

    python tools/labels-eight.py sources/corpora

Leave one label pile and its destination out at a time. Keep the full
outside vocabulary so that a word stays in its original frequency band.
"""
from collections import Counter
import csv
import grid
import importlib

deal=importlib.import_module("labels-deal")
near=deal.near
bands=("All",*deal.rank.bands[:3])
unit=512


def counts(encoded):
    return tuple((encoded//unit**j)%unit for j in range(8))


def build(body,labels,checked):
    tables=[deal.deal(body,labels,b,s) for s in (None,checked) for b in bands]
    assert sum(map(len,labels.values()))<unit
    return [[sum(t[i][j]*unit**n for n,t in enumerate(tables)) for j in range(len(labels))]
            for i in range(len(labels))]


def result(groups,without):
    hist=Counter({0:1})
    own=0
    for name,pages,table in groups:
        if name==without:
            continue
        use=[i for i,p in enumerate(pages) if p!=without]
        here=[[table[i][j] for j in use] for i in use]
        own+=sum(r[i] for i,r in enumerate(here))
        hist=near.combine(hist,near.exact(here))
    total=sum(hist.values())
    actual=counts(own)
    data={counts(k):v for k,v in hist.items()}
    assert len(data)==len(hist)
    tails=[]
    for j in range(8):
        freq=Counter()
        for vector,n in data.items():
            freq[vector[j]]+=n
        tail={}
        c=0
        for value in sorted(freq,reverse=True):
            c+=freq[value]
            tail[value]=c
        tails.append(tail)
    high=[t[v] for t,v in zip(tails,actual)]
    if without=="None":
        prior=list(grid.read_tsv(grid.ROOT/"meaning/labels-deal.tsv"))[:8]
        assert [int(r["high"]) for r in prior]==high
        assert [int(r["own"]) for r in prior]==list(actual)
        print("Smallest",high.index(min(high)),len(hist))
    expected=sum(k[7]*v for k,v in data.items())/total
    single=high[7]
    family=sum(n for v,n in data.items() if min(t[x] for t,x in zip(tails,v))<=single)
    return [without,actual[7],round(expected,5),single,family,total,round(single*100/total,5),round(family*100/total,5)]


def main():
    parts=list(deal.rank.sets())[:-1]
    checked=deal.reliable(set().union(*(labels.keys() for name,body,labels in parts)))
    assert sum(len(words) for _,_,labels in parts for words in labels.values())<unit
    groups=[(name,sorted(labels),build(body,labels,checked)) for name,body,labels in parts]
    omissions=["None"]+[n for n,_,_ in groups]+[p for n,pages,t in groups for p in pages]
    rows=[result(groups,p) for p in omissions]
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/labels-eight.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("omit matches expected high any total percent eight".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
