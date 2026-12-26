"""Compare how often the words in star lines can reproduce adjacent bath words."""
from itertools import permutations
from statistics import mean
import csv
import json
import subprocess
import grid
import importlib
import texts_all

inside = importlib.import_module("plant-star-inside")
made = inside.made


def samples():
    t,_,_ = made.cross.warm.long.layout()
    stars = made.cross.ids(t)[1]
    baths = [p[0] for p in t["pages"] if p[4]=="biological"]
    ids = baths+stars
    assert set(ids)<=texts_all.WORKING_PAGES
    names = {p[0]:p[1] for p in t["pages"] if p[0] in ids}
    groups = {s:[p for p in ids if names[p]==s][:3] for s in sorted(set(names.values()))}
    assert len(groups)==8 and all(len(ps)==3 for ps in groups.values())
    for src,num,pages,_,_ in inside.booksets([]):
        yield src,num,pages,groups
    pos = {p[0]:i for i,p in enumerate(t["pages"])}
    table = dict(t,**{k:[t[k][pos[p]] for p in ids] for k in ("pages","lines")})
    for seed in range(878000,881200,100):
        run = subprocess.run(["node","--no-warnings","--input-type=module","-e",made.script],
                             cwd=grid.ROOT,input=json.dumps(dict(T=table,seed=seed)),
                             text=True,encoding="utf8",stdout=subprocess.PIPE,check=True)
        pages = dict(zip(ids,json.loads(run.stdout),strict=True))
        yield "Fake",seed,pages,groups


def counts(source,target):
    words = {w for ws in source for w in ws if w.isalpha()}
    pairs = {(w,v) for ws in source for w,v in zip(ws,ws[1:]) if w!=v and w in words and v in words}
    familiar = eligible = possible = adjacent = 0
    for ws in target:
        known = [w for w in ws if w in words]
        familiar += len(known)
        eligible += len(set(known))>=2
        possible += any(p in pairs for p in permutations(set(known),2))
        adjacent += any(p in pairs for p in zip(ws,ws[1:]))
    return [len(target),familiar,eligible,possible,adjacent]


def rows():
    for src,num,pages,groups in samples():
        ref = {s:[ws for p in ps for ws in inside.books.take(pages[p],190)] for s,ps in groups.items() if s.startswith("M")}
        star = {s:[ws for p in ps for ws in inside.books.take(pages[p],320)] for s,ps in groups.items() if s.startswith("T")}
        assert len(ref)==len(star)==4
        for s,target in star.items():
            by = {k:counts(source,target) for k,source in ref.items()}
            by["All"] = list(map(sum,zip(*by.values())))
            for k,r in by.items():
                yield [src,num,s,k,*r,round(100*r[1]/(3840 if k=="All" else 960),4),round(100*r[3]/r[2],4)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-baths.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run sheet bath lines familiar eligible possible adjacent known rate".split())
        wr.writerows(data)
    def gap(group,j):
        return mean(r[j] for r in group if r[2]!="T2")-next(r[j] for r in group if r[2]=="T2")
    for src in ("ZL","IT","RF"):
        sub = [r for r in data if r[0]==src]
        for k in sorted(set(r[3] for r in sub)):
            group = [r for r in sub if r[3]==k]
            print(src,k,[r[-1] for r in group],round(gap(group,-1),3))
            if k=="All":
                for j in (-2,-1):
                    gaps = [gap([r for r in data if r[1]==seed and r[3]==k],j) for seed in range(878000,881200,100)]
                    print([r[j] for r in group],sum(g>=gap(group,j) for g in gaps))
