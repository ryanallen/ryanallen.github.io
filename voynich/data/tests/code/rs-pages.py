"""Attribute the difference between two counts to changes on individual pages.

    python tools/rs-pages.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
from math import comb,isclose
import random

readers=importlib.import_module("rs-places").rs.readers


def words(rows):
    pages=defaultdict(list)
    for r in rows:
        if r["unit"]=="P" and not r["sequence"]:
            pages[r["page"]].extend(grid.words_of(r["body"],False))
    return dict(pages)


def filter_words(ws):
    return Counter(w for w in ws if w.isalpha() and w.endswith(("or","os")))


def count(pile):
    stems=Counter()
    for w,n in pile.items():
        stems[w[:-1]]+=n
    s=sum(n for w,n in pile.items() if w.endswith("s"))
    n=sum(pile.values())
    hits=sum(stem+"s" in pile and stem+"r" in pile for stem in stems)
    expected=sum(1-(comb(s,k)+comb(n-s,k))/comb(n,k) for k in stems.values() if k>=2)
    return n,s,hits,expected


def compare(name,base,other):
    for p in sorted(set(base)|set(other)):
        a,b=filter_words(base.get(p,[])),filter_words(other.get(p,[]))
        state=("First missing" if p not in base else "Second missing" if p not in other
               else "Same" if a==b else "Changed")
        n,s,h,e=count(a)
        t,u,g,f=count(b)
        change=(g-f)-(h-e)
        if state=="Same":
            assert abs(change)<1e-8
        yield [name,p,state,n,s,h,round(e,7),t,u,g,round(f,7),round(change,7)]


def fake():
    rng=random.Random(339)
    pages={}
    for i in range(100):
        pages[str(i)]=[rng.choice("abcd")+"o"+rng.choice("rrrrs") for _ in range(18)]
    changed={p:list(ws) for p,ws in pages.items()}
    del changed["0"]
    for p in range(1,11):
        w=changed[str(p)].pop()
        changed[str(p)].extend([w[0],w[1:]])
    return pages,changed


def main():
    assert isclose(count(Counter(["or","or","sos"]))[-1],2/3)
    base=words(grid.read_voynich())
    sets=[(name,base,words(readers.read(file,readers.t.DEV))) for name,file in
          (("Takahashi","IT2a-n.txt"),("Reference","RF1b-e.txt"))]
    rows=[]
    for name,a,b in [("Nonsense",*fake()),*sets]:
        part=list(compare(name,a,b))
        rows+=part
        changed=Counter(r[2] for r in part)
        if name=="Nonsense":
            assert changed=={"Same":89,"Changed":10,"Second missing":1}
        diff=sum(r[-1] for r in part)
        print(name,changed,[round(sum(r[i] for r in part),5) for i in (5,6,9,10,11)])
        print([(k,round(sum(r[-1] for r in part if r[2]==k),5)) for k in changed])
        print("Range",round(diff-max(r[-1] for r in part),4),round(diff-min(r[-1] for r in part),4))
        if name!="Nonsense":
            print(sorted(part,key=lambda v:v[-1])[:4])
            print(sorted(part,key=lambda v:-v[-1])[:2])
    with (grid.ROOT/"meaning/rs-pages.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy page state first s both expected other end mixed average change".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
