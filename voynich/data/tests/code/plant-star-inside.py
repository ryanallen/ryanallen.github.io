"""Compare equal disjoint stretches of a single section."""
import importlib
import json
import subprocess
import csv
import numpy as np
import grid
import texts_all

books = importlib.import_module("plant-star-books")
fake = books.fake
made = fake.made


def booksets(starts):
    t,_,_ = made.cross.warm.long.layout()
    plants,stars = made.cross.ids(t)
    baths = [p[0] for p in t["pages"] if p[4]=="biological"]
    assert len(baths)==16 and set(baths)<=texts_all.WORKING_PAGES
    groups = dict(Plants=plants,Baths=baths,Stars=stars)
    names = plants+baths+stars
    sheet = {p[0]:p[1] for p in t["pages"]}
    for src in ("ZL","IT","RF"):
        pages = {p:[] for p in names}
        for r in texts_all.copy(src):
            if r["page"] in pages:
                pages[r["page"]].append(r["w"])
        yield src,0,pages,groups,sheet
    at = {p[0]:i for i,p in enumerate(t["pages"])}
    table = dict(t,**{k:[t[k][at[p]] for p in names] for k in ("pages","lines")})
    for seed in starts:
        run = subprocess.run(["node","--no-warnings","--input-type=module","-e",made.script],
                             cwd=grid.ROOT,input=json.dumps(dict(T=table,seed=seed)),
                             text=True,encoding="utf8",stdout=subprocess.PIPE,check=True)
        pages = dict(zip(names,json.loads(run.stdout),strict=True))
        assert [[len(ws) for ws in pages[p]] for p in names]==[[r[0] for r in a] for a in table["lines"]]
        yield "Fake",seed,pages,groups,sheet


def samples():
    for kind,src,pair in books.rem():
        a,b = pair
        yield kind,src,0,-1,-1,[books.take(a,2400),[ws[::-1] for ws in reversed(books.take([ws[::-1] for ws in reversed(b)],2400))]]
    for src,num,pages,groups,sheet in booksets(range(864000,865600,100)):
        for name,ps in groups.items():
            size = {p:sum(map(len,pages[p])) for p in ps}
            assert sum(size.values())>=4800
            def used(order):
                seen = set()
                total = 0
                for p in order:
                    if total>=2400:
                        break
                    seen.add(p)
                    total += size[p]
                return seen
            left,right = used(ps),used(reversed(ps))
            shared = len({sheet[p] for p in left}&{sheet[p] for p in right})
            lines = [ws for p in ps for ws in pages[p]]
            a = books.take(lines,2400)
            b = [ws[::-1] for ws in reversed(books.take([ws[::-1] for ws in reversed(lines)],2400))]
            yield name,src,num,len(left&right),shared,[a,b]


def rows():
    for name,src,num,pages,sheets,parts in samples():
        groups = fake.pools(parts)
        for i,side in enumerate(("First","Last")):
            a,b = groups[i],groups[1-i]
            pairs = fake.agree.sample(a,None)
            shared = len(pairs.keys() & fake.agree.sample(b,None).keys())
            yield [name,src,num,pages,sheets,side,len(pairs),shared,*fake.evaluate(pairs,b,199,np.random.default_rng(860+i))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-inside.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section source run pages sheets side pairs shared lines hits expected extra high".split())
        wr.writerows(data)
    for side in ("First","Last"):
        sub = [r[-2] for r in data if r[5]==side and r[0] in ("Prose","Verse")]
        print(side,min(sub),max(sub))
    for r in data:
        if r[1] in ("ZL","IT","RF"):
            print(*r,sum(q[-2]>=r[-2] for q in data if q[0]==r[0] and q[5]==r[5] and q[2]))
