"""Compare the same star lines with two sets of plant pages and the baths."""
import csv
import importlib
import json
import subprocess
from statistics import mean
import grid
import texts_all

previous = importlib.import_module("plant-star-baths")
made = previous.made
take = previous.inside.books.take


def inputs(starts):
    t,_,_ = made.cross.warm.long.layout()
    refs = {}
    for name,h,part in (("Plants A","1","herbal"),("Plants B","2","herbal"),("Baths","2","biological")):
        pages = [p[0] for p in t["pages"] if p[3]==h and p[4]==part]
        d = len(pages)//4
        refs[name] = [pages[j:j+d] for j in range(0,len(pages),d)]
    stars = {s:[p[0] for p in t["pages"] if p[1]==s][:3] for s in ("T1","T2","T5","T6")}
    use = [i for i,p in enumerate(t["pages"]) if p[1].startswith("T") or
           (p[3],p[4]) in (("1","herbal"),("2","herbal"),("2","biological"))]
    ids = [t["pages"][i][0] for i in use]
    assert len(ids)==130 and set(ids)<=texts_all.WORKING_PAGES
    for src in ("ZL","IT","RF"):
        pages = {p:[] for p in ids}
        for r in texts_all.copy(src):
            if r["page"] in pages:
                pages[r["page"]].append(r["w"])
        yield src,0,refs,stars,pages
    table = dict(t,**{k:[t[k][i] for i in use] for k in ("pages","lines")})
    for seed in starts:
        run = subprocess.run(["node","--no-warnings","--input-type=module","-e",made.script],
                             cwd=grid.ROOT,input=json.dumps(dict(T=table,seed=seed)),
                             text=True,encoding="utf8",stdout=subprocess.PIPE,check=True)
        yield "Fake",seed,refs,stars,dict(zip(ids,json.loads(run.stdout),strict=True))


def counts(refs,stars,pages):
    for name,sets in refs.items():
        samples = [take([ws for p in part for ws in pages[p]],436) for part in sets]
        assert len(samples)==4
        for s,ps in stars.items():
            target = [ws for p in ps for ws in take(pages[p],320)]
            r = list(map(sum,zip(*(previous.counts(lines,target) for lines in samples))))
            yield [name,s,*r,round(100*r[1]/3840,4),round(100*r[3]/r[2],4)]


def gap(group,j):
    return mean(r[j] for r in group if r[3]!="T2")-next(r[j] for r in group if r[3]=="T2")


if __name__=="__main__":
    data = [[src,num,*r] for src,num,refs,stars,pages in inputs(range(883000,885400,100))
            for r in counts(refs,stars,pages)]
    with (grid.ROOT/"meaning/plant-star-source.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run kind sheet lines familiar eligible possible adjacent known rate".split())
        wr.writerows(data)
    for src in ("ZL","IT","RF"):
        for kind in ("Plants A","Plants B","Baths"):
            group = [r for r in data if r[0]==src and r[2]==kind]
            print(src,kind,[r[-1] for r in group],round(gap(group,-1),4),round(gap(group,-2),4))
        for other in ("Plants A","Plants B"):
            def difference(rows):
                return gap([r for r in rows if r[2]=="Baths"],-1)-gap([r for r in rows if r[2]==other],-1)
            observed = difference([r for r in data if r[0]==src])
            print(src,other,round(observed,3),sum(difference([r for r in data if r[1]==n])>=observed
                                                for n in range(883000,885400,100)))
