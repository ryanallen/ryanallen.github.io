"""Can the busiest vocabulary on a sheet arise from the writer's shared habits?"""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

made = importlib.import_module("star-made-up")
aside = made.aside
sites = made.sites


def context():
    sheets,_ = aside.setup()
    warm = sites.other.around.warm
    t,w,starts = warm.long.layout()
    t,w,_ = warm.subset(t,"Stars",w,starts)
    _,_,source,_,_ = next(sites.sources())
    names = {l for p in sheets for l,_,a in source[p]}
    exclude = {l for _,_,d in sites.readings.copies(names) for l,a in d.items() if sites.word in a}
    assert len(exclude)==122
    def trial(job):
        method,seed = job
        table = t
        if method=="Separate":
            table = dict(t,pages=[[p,p,*rest] for p,s,*rest in t["pages"]])
        values = warm.generate(table,seed,method,w,made.code) if seed else w
        pages = {p:[(l,i,[values[p,l,j] for j in range(i-1,i-1+len(a))]) for l,i,a in source[p]] for p in sheets}
        return pages
    return sheets,exclude,trial


def rows():
    sheets,exclude,trial = context()
    def report(job):
        pages = trial(job)
        fresh = {l for p in sheets for l,_,a in pages[p] if sites.word in a}
        out = []
        for label,gone in [("Names",exclude),("Extra",exclude|fresh)]:
            vals = {p:aside.measure(pages[p],gone) for p in sheets}
            least = min(sum(len(a) for l,_,a in parts if l not in gone) for parts in pages.values())
            if not all(vals.values()):
                out.append([*job,label,least,0,"-",0,0,0,0])
                continue
            def pair(s):
                a,b = [np.mean([vals[p][2] for p in sheets if (sheets[p]==s)==k]) for k in (True,False)]
                return [round(a,6),round(a-b,6)]
            best = max(sorted(set(sheets.values())),key=lambda s:pair(s)[0])
            out.append([*job,label,least,1,best,*pair(best),*pair("T2")])
        return out
    yield from report(("Book",0))
    with ThreadPoolExecutor(3) as pool:
        for group in pool.map(report,[(r,679000+100*j) for j in range(32) for r in ("Shared","Separate")]):
            yield from group


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-sheet-fake.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed omit least valid best high gap t2 diff".split())
        wr.writerows(data)
    print(data[:2])
    for j in range(2,6):
        group = [r for r in data[j::4] if r[4]]
        a = np.array([r[6:] for r in group])
        print(data[j][:3],len(group),a.mean(0).round(4),np.sum(a>=data[0][6:],axis=0),
              sum(r[5]=="T2" for r in group))
