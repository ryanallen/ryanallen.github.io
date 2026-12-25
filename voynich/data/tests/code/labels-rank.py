"""Rank labels by the number of other pages containing them in paragraphs.

    python tools/labels-rank.py sources/corpora

Compute exact chances for draws of the same spelling length from outside
the page. Latin chapter titles are omitted from paragraph counts.
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib

near=importlib.import_module("labels-near")
latin=importlib.import_module("labels-herbal")
bands=("None","1 to 4","5 to 19","20 to 49","50 or more")


def band(n):
    return bands[sum(n>=x for x in (1,5,20,50))]


def sets():
    groups,body,labels=near.sample()
    pages=defaultdict(set)
    for r in grid.read_voynich():
        if r["unit"]=="P" and not r["sequence"] and body[r["page"]]:
            pages[r["section"],r["hand"]].add(r["page"])
    for (section,hand,_),chosen in groups.items():
        keys=pages[section,hand]
        assert set(chosen)<=keys
        yield near.NAMES[section]+" hand "+hand,{p:body[p] for p in sorted(keys)},{p:labels[p] for p in chosen}
    entries=latin.chapters()
    yield "Latin",{p:b for p,name,b in entries},{p:set(name) for p,name,b in entries if len(name)==1 and len(name[0])>=4}


def score(book,body,labels):
    for p,tags in sorted(labels.items()):
        own=set(body[p])
        frequency=Counter(w for q,text in body.items() if q!=p for w in set(text))
        counts=Counter(w for q,text in body.items() if q!=p for w in text)
        assert len(frequency)==len(counts)
        for w in sorted(tags):
            n=frequency[w]
            rank=1+sum(v>n for v in frequency.values()) if n else "-"
            options=[v for v in counts if len(v)==len(w)]
            group=[v for v in options if band(frequency[v])==band(n)]
            row=[book,p,w,len(w),len(body)-1,n,band(n),rank,int(w in own)]
            for pool in (options,group):
                total=sum(counts[v] for v in pool)
                if not pool:
                    row.extend([0,"-","-"])
                else:
                    row.extend([len(pool),round(sum(v in own for v in pool)/len(pool),8),
                                round(sum(counts[v] for v in pool if v in own)/total,8)])
            yield row


def report(rows):
    for label in ("All",*bands):
        group=[r for r in rows if label=="All" or r[6]==label]
        data=[label,len(group),sum(r[8] for r in group)]
        for j in (9,12):
            ok=[r for r in group if r[j]]
            data.extend([len(ok),sum(r[8] for r in ok),*(round(sum(r[i] for r in ok),3) for i in (j+1,j+2))])
        print(*data)


def main():
    rows=[]
    for book,body,labels in sets():
        here=list(score(book,body,labels))
        rows.extend(here)
        print(book,len(body),len(here),sum(r[8] for r in here))
    voy=[r for r in rows if r[0]!="Latin"]
    assert len(voy)==256 and sum(r[8] for r in voy)==17
    for part in (voy,[r for r in rows if r[0]=="Latin"]):
        report(part)
        for r in part:
            if r[8]:
                print(*r[:9])
    with (grid.ROOT/"meaning/labels-rank.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book page label size pages outside band rank own options type word within same weighted".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
