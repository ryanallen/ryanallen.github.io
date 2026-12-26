"""Test the placement of one-use words in the second hand, by section."""
from collections import Counter,defaultdict
from itertools import product
from statistics import mean
import importlib
import csv
import numpy as np
import grid

apart = importlib.import_module("plant-letter-apart")
edge = apart.edge


def cases(section,starts):
    t,w,_ = edge.warm.long.layout()
    allowed = edge.made.sites.readings.texts_all.WORKING_PAGES
    assert all(p[0] in allowed for p in t["pages"])
    take = [i for i,p in enumerate(t["pages"]) if p[3]=="2" and p[4]==section]
    warmup = [i for i in range(len(t["pages"])) if i not in take][:2]
    small = dict(t,**{k:[t[k][i] for i in warmup+take] for k in ("pages","lines")})
    names = {p[0]:p[1] for p in small["pages"][2:]}
    assert len(names)==(20 if section=="herbal" else 16)
    assert set(Counter(names.values()).values())=={4}
    raw = {k:v for k,v in w.items() if k[0] in names}
    lines = {l:p[0] for p,ls in zip(t["pages"],t["lines"]) if p[0] in names for _,_,_,_,l in ls}
    for src,space,text in edge.made.sites.readings.copies(set(lines)):
        if space=="Closed":
            pages = {p:[] for p in names}
            for l,p in lines.items():
                pages[p].extend(v for v in text.get(l,[]) if v.isalpha())
            if src=="ZL":
                assert pages==edge.words(raw,names)
            yield src,0,pages,names
    for seed in starts:
        words = edge.warm.generate(small,seed,"Usual",raw,edge.made.code)
        yield "Usual",seed,edge.words(words,names),names


def sides(pages,names):
    groups = defaultdict(list)
    total = Counter(w for ws in pages.values() for w in ws)
    singles,repeats = {},{}
    for p,ws in pages.items():
        groups[names[p]].append(p)
        singles[p] = [w for w in ws if total[w]==1]
        repeats[p] = [w for w in ws if total[w]>1]
    vals = defaultdict(list)
    for ps in groups.values():
        assert [p[-1] for p in ps]==list("rvrv")
        scores = defaultdict(list)
        for p,q in product(ps[:2],ps[2:]):
            label = "Across" if p[-1]!=q[-1] else "Front" if p[-1]=="r" else "Back"
            def vec(w):
                return np.array([int(c in w) for c in apart.letters])
            a,b = repeats[p],repeats[q]
            if not a or not b:
                continue
            d = len(b)*sum(map(vec,a))-len(a)*sum(map(vec,b))
            s = [int(np.sign((vec(u)-vec(v))@d)) for u in singles[p] for v in singles[q] if len(u)==len(v)]
            if s:
                scores[label].append(50+50*mean(s))
        for label,ls in scores.items():
            vals[label].append(mean(ls))
    return [round(mean(vals[k]),6) if vals[k] else -1 for k in ("Front","Back","Across")]


def rows():
    for label,section in [("Plants","herbal"),("Baths","biological")]:
        for src,seed,pages,names in cases(section,range(826000,828400,100)):
            assert min(map(len,pages.values()))>=36
            sub = {p:ws[-36:] for p,ws in pages.items()}
            result = apart.score(dict(apart.sheets(sub,names,0)))
            yield [label,src,seed,len(pages),*result,*sides(sub,names)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-second.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section source trial pages sheets right mixed low high wins ways matches front back across".split())
        wr.writerows(data)
    for r in data:
        if not r[2]:
            scores = [t[5] for t in data if t[0]==r[0] and t[2]]
            print(*r,round(mean(scores),3),sum(x>=r[5] for x in scores))
    print(min(min(r[-3:]) for r in data))
