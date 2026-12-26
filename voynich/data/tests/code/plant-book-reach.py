"""Compare the reach of frequent words in forty-word extracts from herbals."""
from collections import Counter
import csv
import importlib
from math import comb
from statistics import mean
import grid
import formula

prior = importlib.import_module("plant-own-favorites")
edge = prior.edge


def books():
    copies = {src:pages for src,pages,*_ in prior.ranks.prior.test.size.sample()}
    ids = [p for p in copies["ZL"] if min(len(d[p]) for d in copies.values())>=40][:60]
    for src,pages in copies.items():
        yield src,0,[pages[p] for p in ids]
    for src,reader in [("Latin prose",formula.alchemical_entries),("Latin verse",formula.macer_entries)]:
        entries = [[w for l in e["lines"] for w in l] for e in reader()]
        yield src,0,[ws for ws in entries if len(ws)>=40][:60]
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    for seed in range(789000,789800,100):
        for src,rule in [("Usual","2 1"),("Favorites","2 1.5")]:
            out = edge.warm.generate(t,seed,rule,w,prior.code)
            pages = edge.words(out,labels)
            yield src,seed,[pages[p] for p in ids]


def rows():
    for src,seed,entries in books():
        assert len(entries)==60 and min(map(len,entries))>=40
        for name,part in [("Start",slice(40)),("End",slice(-40,None))]:
            sample = [ws[part] for ws in entries]
            c = Counter(w for ws in sample for w in ws)
            order = sorted(c,key=lambda w:(-c[w],w))
            seen = Counter(w for ws in sample for w in set(ws))
            assert sum(c.values())==2400
            for a,b in [(2,12),(13,35)]:
                selected = order[a-1:b]
                uses = sum(c[w] for w in selected)
                repeat = uses-sum(seen[w] for w in selected)
                mixed = uses-sum(60*(1-comb(2360,c[w])/comb(2400,c[w])) for w in selected)
                yield [src,seed,name,a,b,len(c),uses,round(100*uses/2400,4),repeat,round(mixed,4),
                       round(100*(repeat-mixed)/uses,4)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-book-reach.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial part first last spellings uses share repeat expected extra".split())
        wr.writerows(data)
    for src in dict.fromkeys(r[0] for r in data):
        print(src,*[[round(mean(r[i] for r in data if (r[0],r[2],r[3])==(src,p,a)),2)
                     for i in [7,10]] for p in ("Start","End") for a in (2,13)])
