"""How many readings have a chance to move when words are matched closely?

    python tools/rs-room.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
from fractions import Fraction
import importlib
from math import comb
import grid

align = importlib.import_module("rs-align")
near = importlib.import_module("labels-near")


def data():
    keys = align.same.rs.readers.t.DEV
    other = [{r["locus"]:grid.words_of(r["body"],False) for r in align.same.rs.readers.read(f,keys)
              if r["unit"]=="P"} for f in ("IT2a-n.txt","RF1b-e.txt")]
    for r in grid.read_voynich():
        k = r["locus"]
        if r["unit"]!="P" or r["sequence"]:
            continue
        lines = [grid.words_of(r["body"],False)]+[d.get(k,[]) for d in other]
        kind = (len(set(map(len,lines)))==1,)
        for i,(a,b,c),left,right in align.compare(lines):
            yield r["page"],r["hand"],kind+(left,right),a,a!=b,a!=c


def score(text,group,rows):
    blocks = defaultdict(list)
    for page,hand,kind,word,it,rf in rows:
        blocks[group(page,hand,kind,word)].append((it,rf))
    dist = Counter({0:1})
    movable = observed = 0
    for block in blocks.values():
        n = len(block)
        a = sum(x for x,y in block)
        b = sum(y for x,y in block)
        both = sum(x and y for x,y in block)
        observed += both
        if 0<a<n and 0<b<n:
            movable += both
        part = Counter({j:comb(a,j)*comb(n-a,b-j) for j in range(max(0,b+a-n),min(a,b)+1)})
        assert sum(part.values())==comb(n,b)
        dist = near.combine(dist,part)
    total = sum(dist.values())
    average = sum(i*n for i,n in dist.items())/total
    p = Fraction(sum(n for i,n in dist.items() if i>=observed),total)
    assert dist[observed]>0
    print(text,p)
    return [text,observed,movable,min(dist),max(dist),f"{average:.4f}",f"{float(100*p):.6f}"]


def main():
    check = [("",1,0,"as",True,True),("",1,0,"os",False,False)]
    assert score("toy",lambda p,h,k,w:w[-1],check)[-1]=="50.000000"
    rows = list(data())
    assert len(rows)==1568
    tests = [
        ("Same page and last letter",lambda p,h,k,w:(p,w[-1])),
        ("Also match position rule",lambda p,h,k,w:(p,w[-1],k)),
        ("Same page and whole word",lambda p,h,k,w:(p,w)),
        ("Same hand and whole word",lambda p,h,k,w:(h,w)),
        ("Same word anywhere",lambda p,h,k,w:w)]
    out = [score(text,key,rows) for text,key in tests]
    print(*out,sep="\n")
    with (grid.ROOT/"meaning/rs-room.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("match both free low high average chance".split())
        w.writerows(out)


if __name__=="__main__":
    main()
