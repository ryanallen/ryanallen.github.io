"""Choose the least familiar sheet once for both measures and vary the preference."""
import csv
import importlib
from statistics import mean
import grid

m = importlib.import_module("plant-star-mood")
options = {"Usual":m.original,"Middle":m.larger.replace("?0.50:","?0.375:"),"More":m.larger}
assert len(set(options.values()))==3


def measure(pages,groups,real):
    refs = [[ws for p in ps for ws in m.bath.inside.books.take(pages[p],190)] for s,ps in groups.items() if s.startswith("M")]
    table = {}
    for s,ps in groups.items():
        if s.startswith("T"):
            target = [ws for p in ps for ws in m.bath.inside.books.take(pages[p],320)]
            r = list(map(sum,zip(*(m.bath.counts(v,target) for v in refs))))
            table[s] = [100*r[1]/3840,100*r[3]/r[2]]
    use = "T2" if real else min(table,key=lambda k:table[k][0])
    best = min(table,key=lambda k:table[k][1])
    diff = [mean(v[i] for k,v in table.items() if k!=use)-table[use][i] for i in (0,1)]
    total,distinct,_,size = m.switch.measure({p:pages[p] for p in sorted(m.starids)})
    return [use,best,*[round(v,5) for v in diff],total,distinct,size]


def rows(starts,choices=options):
    goals = {}
    baths = {}
    for label,js in choices.items():
        try:
            m.bath.made.script = js
            for src,num,pages,groups in m.samples(starts):
                if num:
                    ref = [pages[p] for p in pages if p not in m.starids]
                    assert len(ref)==16 and baths.setdefault(num,ref)==ref
                vals = measure(pages,groups,not num)
                if not num:
                    if src not in goals:
                        goals[src] = vals[2:]
                        yield [src,0,"Book",*vals,*([0]*6)]
                    continue
                for reading,goal in goals.items():
                    err = [abs(v-g) for v,g in zip(vals[2:],goal)]
                    miss = 100*mean(v/g for v,g in zip(err,goal))
                    yield [reading,num,label,*vals,*[round(v,5) for v in err],round(miss,5)]
        finally:
            m.bath.made.script = m.original


def save(data,name,choices=options):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run setting sheet best known pairs doubles variety types errknown errpairs errdoubles errvariety errtypes miss".split())
        wr.writerows(data)
    for src in ("ZL","IT","RF"):
        groups = [[r for r in data if r[0]==src and r[2]==k] for k in choices]
        for sub in groups:
            print(src,sub[0][2],sum(r[3]==r[4] for r in sub),round(mean(r[-1] for r in sub),3),
                  [sum(b[j]<a[j] for a,b in zip(groups[0],sub,strict=True)) for j in range(10,16)],
                  sum(b[11]<a[11] and b[12]>a[12] for a,b in zip(groups[0],sub,strict=True)))


if __name__=="__main__":
    save(list(rows(range(895000,897400,100))),"plant-star-one-sheet")
