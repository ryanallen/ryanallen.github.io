"""Keep a pair's overall count on each page and test how it splits at breaks.

    python tools/joins-carry.py sources/corpora
"""
import csv
import importlib
import numpy as np
import grid

chance=importlib.import_module("joins-chance")
hands=chance.hands


def split(inside,cross,total):
    w=np.zeros(len(cross))
    for i,p in enumerate(cross):
        if 0<=total-i<len(inside):
            w[i]=p*inside[total-i]
    return w/w.sum()


def check(pages,key,sign):
    dist=np.ones(1)
    total=obs=0
    expected=0.
    for page in pages:
        inside,cross=[hands.links(page,t) for t in (False,True)]
        first=chance.distribution(inside,key)
        other=chance.distribution(cross,key)
        expected+=np.arange(len(first))@first
        count=inside.count(key)+cross.count(key)
        obs+=cross.count(key)
        total+=count
        dist=np.convolve(dist,split(first,other,count))
    counts=np.arange(len(dist))
    allowed=(total-counts>=1.5*expected) if sign>0 else (total-counts<.5*expected)
    assert expected>=5 and allowed[obs] and dist[obs]>0
    old=counts@dist
    dist*=allowed
    dist/=dist.sum()
    # Conditioning on each page total cancels any common odds factor.
    # A fourfold preference inside and none across tips the same split.
    fake=dist*4.**(-sign*counts)
    fake/=fake.sum()
    tail=dist.cumsum() if sign>0 else dist[::-1].cumsum()[::-1]
    detect=tail<=.05+1e-12
    return [total-obs,round(expected,3),obs,round(old,3),round(counts@dist,3),
            round(100*tail[obs],4),round(100*dist[detect].sum(),3),round(100*fake[detect].sum(),3)]


def main():
    assert np.allclose(split([.5,.5],[.5,.5],1),[.5,.5])
    _,one,two=next(hands.groups())
    rules=[hands.choose(p) for p in [one,two]]
    out=[]
    for key in sorted(rules[0].keys()&rules[1].keys()):
        if rules[0][key]!=rules[1][key]:
            continue
        for h,pages in enumerate([one,two],1):
            out.append(["".join(key),h,*check(pages,key,rules[0][key])])
    print(*out,sep="\n")
    with (grid.ROOT/"meaning/joins-carry.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pair hand inside random breaks before after rare continuous reset".split())
        w.writerows(out)


if __name__=="__main__":
    main()
