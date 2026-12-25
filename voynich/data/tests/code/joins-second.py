"""Check k and t at the second word after holding the opening word fixed.

    python tools/joins-second.py sources/corpora
"""
from collections import Counter
import csv
import importlib
from itertools import islice
import numpy as np
import grid

tall=importlib.import_module("joins-tall")


def compare():
    src=iter(tall.sample())
    while True:
        triple=list(islice(src,3))
        if not triple:
            break
        (_,s,h,a,x),(_,_,_,_,y),(_,_,_,b,z)=triple
        assert y==z
        yield a,b,x,y


def score(label,lines,sign,rng):
    head=sum(w[0].startswith(sign) for w in lines)
    expected=sum(sum(v.startswith(sign) for v in w)/len(w) for w in lines)
    rest=[w[1:] for w in lines if len(w)>1]
    second=sum(w[0].startswith(sign) for w in rest)
    p=np.array([sum(v.startswith(sign) for v in w)/len(w) for w in rest])
    counts=np.zeros(10000,dtype=int)
    # A uniformly shuffled remainder has this chance of the sign in second place.
    for i in range(0,len(p),100):
        q=p[i:i+100]
        counts+=(rng.random((len(q),10000))<q[:,None]).sum(axis=0)
    return [label,sign,len(lines),head,round(expected,3),len(p),second,round(sum(p),3),
            int(sum(counts<=second)),int(sum(counts>=second))]


def main():
    pairs=list(compare())
    assert len(pairs)==3038
    print("First sign changes",Counter((x[0][0],y[0][0]) for a,b,x,y in pairs
           if x[0][0]!=y[0][0] and (x[0][0] in "kt" or y[0][0] in "kt")))
    rng=np.random.default_rng(250)
    out=[]
    for name,rule in [("All",lambda b,x,y:True),
                      ("Same first sign",lambda b,x,y:x[0][0]==y[0][0]),
                      ("Same first word",lambda b,x,y:x[0]==y[0]),
                      ("Same word and break",lambda b,x,y:x[0]==y[0] and not b),
                      ("Same first two words and break",lambda b,x,y:not b and len(x)>1 and x[:2]==y[:2])]:
        lines=[x for a,b,x,y in pairs if not a and rule(b,x,y)]
        out.extend(score(name,lines,sign,rng) for sign in "kt")
    print(*out,sep="\n")
    with (grid.ROOT/"meaning/joins-second.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group letter lines first expected usable second chance low high".split())
        w.writerows(out)


if __name__=="__main__":
    main()
