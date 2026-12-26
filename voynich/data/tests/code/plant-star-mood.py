"""Vary a star sheet's preference for rare spellings without choosing its words."""
import csv
import json
import subprocess
import importlib
from statistics import mean
import grid
import texts_all

bath = importlib.import_module("plant-star-baths")
starids = frozenset(r["page"] for r in texts_all.R if r["sheet"].startswith("T"))-{"f115r"}
assert len(starids)==14
switch = importlib.import_module("recipe-word-switch")
original = bath.made.script
larger = original.replace("const w=new Writer(T,seed);", """
const w=new Writer(T,seed);
const page=w.page;
w.page=function(i){
  this.p.sigma_tau=T.pages[i][4]==='stars'?0.50:0.25;
  return page.call(this,i);
};
""")


def score(pages,groups,real):
    seen = {s:[ws for p in ps for ws in bath.inside.books.take(pages[p],190)] for s,ps in groups.items() if s.startswith("M")}
    rates = {}
    for s,ps in groups.items():
        if s.startswith("T"):
            target = [ws for p in ps for ws in bath.inside.books.take(pages[p],320)]
            r = list(map(sum,zip(*(bath.counts(v,target) for v in seen.values()))))
            rates[s] = (100*r[1]/3840,100*r[3]/r[2])
    def gap(i):
        return max(mean(q[i] for k,q in rates.items() if k!=s)-v[i] for s,v in rates.items() if not real or s=="T2")
    assert starids<=pages.keys()
    ds = switch.measure({p:pages[p] for p in sorted(starids)})
    return [round(gap(0),5),round(gap(1),5),ds[0],ds[1],ds[3]]


def samples(starts):
    gen = bath.samples()
    for _ in range(3):
        sample = next(gen)
        yield sample
    groups = sample[-1]
    t,_,_ = bath.made.cross.warm.long.layout()
    ids = [p[0] for p in t["pages"] if p[4]=="biological"]+bath.made.cross.ids(t)[1]
    pos = {p[0]:i for i,p in enumerate(t["pages"])}
    table = dict(t,**{k:[t[k][pos[p]] for p in ids] for k in ("pages","lines")})
    for seed in starts:
        run = subprocess.run(["node","--no-warnings","--input-type=module","-e",bath.made.script],
                             cwd=grid.ROOT,input=json.dumps(dict(T=table,seed=seed)),
                             text=True,encoding="utf8",stdout=subprocess.PIPE,check=True)
        yield "Fake",seed,dict(zip(ids,json.loads(run.stdout),strict=True)),groups


def trials(starts,options):
    t,_,_ = bath.made.cross.warm.long.layout()
    assert t["settings"]["sigma_tau"]==0.25 and larger!=original
    old = {}
    for label,script in options.items():
        try:
            bath.made.script = script
            for src,num,pages,groups in samples(starts):
                if num:
                    same = [pages[p] for p in pages if p not in starids]
                    if num not in old:
                        old[num] = same
                    assert same==old[num] and len(same)==16
                yield label,src,num,score(pages,groups,not num)
        finally:
            bath.made.script = original


def rows(starts,options):
    goals = {}
    for label,src,num,values in trials(starts,options):
        if not num:
            if src not in goals:
                yield [src,0,"Book",*values,*([0]*6)]
            goals[src] = values
        else:
            for reading,goal in goals.items():
                errors = [abs(x-y) for x,y in zip(values,goal)]
                yield [reading,num,label,*values,*[round(v,5) for v in errors],
                       round(100*mean(v/y for v,y in zip(errors,goal)),5)]


def save(data,path):
    with (grid.ROOT/("meaning/"+path+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run setting known pairs doubles variety types errknown errpairs errdoubles errvariety errtypes miss".split())
        wr.writerows(data)
    for goal in data[:3]:
        sets = [[r for r in data if r[0]==goal[0] and r[2]==k] for k in dict.fromkeys(r[2] for r in data[3:])]
        print(*goal[:8])
        for sub in sets:
            print(sub[0][2],[round(mean(x[i] for x in sub),3) for i in (3,4,5,6,7,13)],
                  [sum(y[i]<x[i] for x,y in zip(sets[0],sub,strict=True)) for i in range(8,14)])


if __name__=="__main__":
    save(list(rows(range(890000,892400,100),{"Usual":original,"More":larger})),"plant-star-mood")
