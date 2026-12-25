"""Compare pages on one folded sheet with other pages equally far away in the same gathering.

    python tools/pages-fold.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
from statistics import mean

apart = importlib.import_module("pages-apart")
grid = apart.grid


def trios(meta,info):
    bypos = {r[-1]:p for p,r in meta.items()}
    result = []
    for i,p in sorted(bypos.items()):
        for j,q in sorted(bypos.items()):
            r = bypos.get(2*i-j)
            if not r or meta[q][:-1]!=meta[p][:-1] or meta[r][:-1]!=meta[p][:-1]:
                continue
            if len({info[k][0] for k in (p,q,r)})!=3:
                continue
            if info[p][1]==info[q][1]!=info[r][1]:
                result.append((p,q,r))
    return result


def values(book,sets):
    profiles = {p:{w:apart.prob(len(ws),c) for w,c in apart.Counter(ws).items()} for p,ws in book.items()}
    def pair(x,y):
        return sum(v*profiles[y].get(w,0) for w,v in profiles[x].items())
    return [(pair(p,q),pair(p,r)) for p,q,r in sets]


def imitate(rng,meta,words,pages,info,sheet,n):
    pool = defaultdict(list)
    for p,row in meta.items():
        pool[row[:-1]].extend(words[p])
    piles,book = {},{}
    for p in pages:
        key = meta[p][:-1]
        tag = key,info[p][1] if sheet else ""
        if tag not in piles:
            piles[tag] = rng.choices(pool[key],k=n)
        book[p] = rng.choices(piles[tag],k=len(words[p]))
    return book


def main():
    rng = random.Random(219)
    meta,words = apart.sample()
    info = {r["page"]:(r["leaf"],r["sheet"]) for r in grid.read_tsv(grid.ORDERS)
            if r["order"]=="present" and r["page"] in meta}
    sets = trios(meta,info)
    pages = sorted({k for t in sets for k in t})
    groups = defaultdict(list)
    for i,(p,q,r) in enumerate(sets):
        groups[meta[p][3]].append(i)
    rows = []
    def add(label,books):
        vals = [values(b,sets) for b in books]
        for g in sorted(groups)+["Equal weight"]:
            subset = list(groups.values()) if g=="Equal weight" else [groups[g]]
            def score(z,which):
                return mean(mean(z[i][which] for i in ids) for ids in subset)
            pairs = [(score(z,0),score(z,1)) for z in vals]
            first,other = map(mean,zip(*pairs))
            rows.append([label,g,sum(map(len,subset)),len(vals),f"{first:.4f}",f"{other:.4f}",
                         f"{first-other:.4f}",sum(a>b for a,b in pairs)])
    add("Manuscript",[words])
    for n in (150,1500):
        for sheet in (False,True):
            label = ("Sheet" if sheet else "Gathering")+f" of {n} words"
            add(label,(imitate(rng,meta,words,pages,info,sheet,n) for _ in range(300)))
    print(*rows[:len(groups)],sep="\n")
    print(*[r for r in rows if r[1]=="Equal weight"],sep="\n")
    print(len(pages),len(groups),len({frozenset([p,q]) for p,q,r in sets}))
    with (grid.ROOT/"meaning/pages-fold.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind bundle triples books same other extra wins".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
