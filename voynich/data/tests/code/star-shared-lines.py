"""Compare the same clear stretches across all six readings."""
from collections import defaultdict
import csv
import importlib
import random

import grid

marked = importlib.import_module("star-marked")
lone = importlib.import_module("star-lone")


def matches(pages,sheets,pair):
    found = {}
    for p in sheets:
        for l,_,row in pages[p]:
            flags = [w in pair for w in row]
            if lone.score(flags):
                assert l not in found
                found[l] = "".join("x" if k else "-" for k in flags).strip("-")
    return found


def rows():
    sheets,_ = marked.groups.prev.omit.fake.aside.setup()
    found = {}
    for name,space,pages,_,_ in marked.forms.sites.sources():
        if name!="RF":
            found[name,space] = matches(pages,sheets,(marked.a,marked.b))
    for label,space,d in marked.forms.sources():
        if label=="Stars":
            found["RF",space] = matches(marked.select(d,sheets),sheets,(marked.a,marked.b,marked.c))
    for r in grid.read_tsv(grid.ROOT/"meaning/star-marked.tsv"):
        if r["source"]!="RF" or r["rule"]=="Three":
            assert set(found[r["source"],r["spaces"]])==set(r["where"].split())
    names = set.union(*map(set,found.values()))
    raw = {(k,s):d for k,s,d in marked.forms.sites.readings.copies(names)}
    groups = defaultdict(list)
    for l in lone.para.paragraphs():
        if l.split(".")[0] in sheets:
            groups[l.split(".")[0]].append(l)
    def grade(l,rf):
        patterns = [d.get(rf if k=="RF" else l,"") for (k,s),d in found.items()]
        return int(all(patterns)),int(all(patterns) and len(set(patterns))==1)
    def count(order):
        return tuple(map(sum,zip(*(grade(l,order[l]) for l in names))))
    total,same = count({l:l for l in names})
    rng = random.Random(728000)
    high = tight = 0
    for _ in range(4999):
        order = {a:b for p,ls in sorted(groups.items()) for a,b in zip(ls,rng.sample(ls,len(ls)),strict=True)}
        i,j = count(order)
        high += i>=total
        tight += j>=same
    for l in sorted(names):
        yield [l,*(d.get(l,".") for d in found.values()),*grade(l,l),total,same,high,tight,
               *(" ".join(raw[k,"Closed"][l]) for k in ("ZL","IT","RF"))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-shared-lines.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("line z zo i io r ro match strict total same high tight zl it rf".split())
        wr.writerows(data)
    for r in data:
        print(*r[:13])
