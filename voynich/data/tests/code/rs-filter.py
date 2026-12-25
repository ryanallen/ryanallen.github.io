"""Which r and s spellings are lost to each of the agreement checks?

    python tools/rs-filter.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import random

rs=importlib.import_module("rs-places")
ends=("ar","as","or","os","ir","is")


def classify(x,i,words,others):
    if any(q is None for q in others):
        return 0
    if any(len(q)!=len(words) for q in others):
        return 1
    readings=[q[i] for q in others]
    if any(not w.isalpha() or len(w)<2 or w[:-1]!=x[:-1] for w in readings):
        return 2
    if any(w[-1] not in "rs" for w in readings):
        return 3
    if any(w!=x for w in readings):
        return 4
    return 5


def tally(name,base,others):
    eligible=Counter((l.split(".")[0],x[:-1]) for l,ws in base.items() for x in ws
                     if x.isalpha() and len(x)>1 and x[-1] in "rs")
    results=defaultdict(Counter)
    for loc,words in base.items():
        page=loc.split(".")[0]
        for i,x in enumerate(words):
            if not x.isalpha() or x[-2:] not in ends:
                continue
            step=classify(x,i,words,[book.get(loc) for book in others])
            results["All",x[-2:]][step]+=1
            if eligible[page,x[:-1]]>1:
                results["Repeated",x[-2:]][step]+=1
    for key in ("All","Repeated"):
        for pair in ends:
            c=results[key,pair]
            yield [name,key,pair,sum(c.values()),*[c[i] for i in range(6)]]


def artificial(rng,uneven):
    base={}
    other={}
    for p in range(100):
        words=["".join(rng.choices("bcdf",k=2))+pair for _ in range(15) for pair in ends]
        rng.shuffle(words)
        for i in range(9):
            loc=f"{p}.{i}"
            ws=words[10*i:10*i+10]
            base[loc]=ws
            other[loc]=[w[:-1]+("s" if w[-1]=="r" else "r")
                        if rng.random()<(.4 if uneven and w.endswith("as") else .03) else w for w in ws]
    return base,[base,other]


def main():
    assert [classify("as",0,["as"],[test,["as"]]) for test in
            (None,["a","s"],["os"],["al"],["ar"],["as"])]==list(range(6))
    keys=rs.rs.readers.t.DEV
    books=[{r["locus"]:grid.words_of(r["body"],False) for r in rows if r["unit"]=="P" and not r["sequence"]}
           for rows in (grid.read_voynich(),rs.rs.readers.read("IT2a-n.txt",keys),rs.rs.readers.read("RF1b-e.txt",keys))]
    labels=["Zandbergen and Landini","Takahashi","Reference"]
    rows=[]
    for i,name in enumerate(labels):
        rows.extend(tally(name,books[i],books[:i]+books[i+1:]))
    for pair,expected in zip(ends,(772,5,754,119,134,1)):
        assert [r[-1] for r in rows if r[1:3]==["All",pair]]==[expected]*3
    for flag in (False,True):
        rows.extend(tally("Extra as slips" if flag else "Even slips",*artificial(random.Random(337),flag)))
    for row in rows:
        if row[2] in ("as","os") or row[0]==labels[0]:
            print(*row)
    with (grid.ROOT/"meaning/rs-filter.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy group end total missing count before different split same".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
