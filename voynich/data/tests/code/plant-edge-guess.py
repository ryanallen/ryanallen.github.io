"""Choose between smooth and other leaf edges using words on other sheets."""
import csv
from random import Random
from statistics import mean

import grid
import mmap,re,importlib
from collections import Counter,defaultdict
made = importlib.import_module("star-bath-fake")
warm = made.warm
def layout():
    t,w,starts = warm.long.layout()
    t,w,_ = warm.subset(t,"Plants",w,starts)
    names = {p[0]:p[1] for p in t["pages"][2:] if p[2]=="A" and p[3]=="1" and p[4]=="herbal"}
    assert set(names)<=made.sites.readings.texts_all.WORKING_PAGES
    plants = defaultdict(list)
    allowed = b"|".join(re.escape(p.encode()) for p in sorted(names))
    rule = re.compile(rb"(?m)^[^\t\r\n]+\t("+allowed+rb")\t[^\r\n]*")
    with (grid.ROOT/"plants/plants.tsv").open("rb") as f:
        with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
            for hit in rule.finditer(raw):
                p = hit[1].decode()
                assert p in names
                plants[p].append(hit[0].decode("utf8").split("\t")[5:13])
    return t,w,names,plants


def groups(names,plants):
    g = defaultdict(list)
    labels = {}
    for p,s in names.items():
        if len(plants[p])==1:
            value = plants[p][0][3]
            assert value in ("entire","toothed","lobed","wavy")
            labels[p] = int(value=="entire")
            g[s].append(p)
    assert len(labels)==76 and sum(labels.values())==41
    assert all(len({names[p] for p in labels if labels[p]==v})>=2 for v in (0,1))
    return g,labels


def words(values,labels):
    out = {p:[] for p in labels}
    for (p,_,_),w in values.items():
        if p in out:
            out[p].append(w)
    assert all(out.values())
    return out


def overlap(sets):
    return {p:{q:len(u&v)/len(u|v) for q,v in sets.items()} for p,u in sets.items()}


def score(g,labels,counts,sim):
    result = []
    for sheet,held in sorted(g.items()):
        pairs = [(a,b) for a in held for b in held if labels[a] and not labels[b]]
        if not pairs:
            continue
        inside = set(held)
        smooth,other = [[p for p in labels if p not in inside and labels[p]==v] for v in (1,0)]
        value = {p:sum(sim[p][q] for q in smooth)/len(smooth)-sum(sim[p][q] for q in other)/len(other)
                 for p in held}
        def wins(v):
            gaps = [round(v[a]-v[b],12) for a,b in pairs]
            return sum(x>0 for x in gaps),sum(x==0 for x in gaps)
        result.append([sheet,len(pairs),*wins(value),*wins(counts)])
    return result


def summary(trial):
    return [len(trial),sum(r[1] for r in trial),
            *[round(100*mean((r[i]+r[i+1]/2)/r[1] for r in trial),7) for i in (2,4)]]


def rows():
    t,w,names,plants = layout()
    g,labels = groups(names,plants)
    real = words(w,labels)
    counts = {p:len(v) for p,v in real.items()}
    sim = overlap({p:set(v) for p,v in real.items()})
    yield ["Book",0,*summary(score(g,labels,counts,sim))]
    rng = Random(769)
    for i in range(1,2000):
        mixed = labels.copy()
        for ps in g.values():
            values = [labels[p] for p in ps]
            rng.shuffle(values)
            mixed.update(zip(ps,values))
        yield ["Mixed",i,*summary(score(g,mixed,counts,sim))]
    for seed in range(769000,772200,100):
        fake = words(warm.generate(t,seed,"Usual",w,made.code),labels)
        assert counts=={p:len(v) for p,v in fake.items()}
        table = overlap({p:set(v) for p,v in fake.items()})
        yield ["Fake",seed,*summary(score(g,labels,counts,table))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-edge-guess.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed sheets pairs score length".split())
        wr.writerows(data)
    print(len(data),data[0])
    for kind in ("Mixed","Fake"):
        sub = [r for r in data if r[0]==kind]
        print(kind,len(sub),mean(r[4] for r in sub),sum(r[4]>=data[0][4] for r in sub),
              sum(abs(r[4]-50)>=abs(data[0][4]-50) for r in sub),sum(r[5]>=data[0][5] for r in sub))
