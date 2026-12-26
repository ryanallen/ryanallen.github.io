"""Predict chor and chol from lengths and line positions on other bundles."""
from collections import Counter,defaultdict
from functools import lru_cache
import csv
import importlib
from statistics import mean
import grid

trial = importlib.import_module("plant-favorites-here")
edge = trial.edge


@lru_cache(None)
def size(w):
    return len(grid.currier_signs(w))


def cases():
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    lines = {l:(p[0],n,ps,pe) for p,ls in zip(t["pages"],t["lines"]) if p[0] in labels for n,ps,pe,_,l in ls}
    def pack(text):
        data = defaultdict(list)
        for l,(p,n,ps,pe) in lines.items():
            words = text.get(l,[])
            for i,v in enumerate(words):
                if v.isalpha():
                    data[names[p][0]].append((v,(size(v),i==0,i==len(words)-1,ps,pe)))
        assert "".join(data)=="ABCDEFGOQ"
        return data
    def by_line(values):
        return {l:[values.get((p,l,i),"?") for i in range(n)] for l,(p,n,_,_) in lines.items()}
    for src,space,text in edge.made.sites.readings.copies(set(lines)):
        if space=="Closed":
            if src=="ZL":
                assert pack(text)==pack(by_line(w))
            yield src,0,pack(text)
    for seed in range(792000,793200,100):
        for rule in ("Usual","Both"):
            raw = edge.warm.generate(t,seed,rule,w,trial.code)
            yield rule,seed,pack(by_line(raw))


def measure(data,terms):
    den,hits = Counter(),Counter()
    counts,found = defaultdict(Counter),defaultdict(Counter)
    for k,places in data.items():
        for w,slot in places:
            for n in (0,1,3,5):
                field = slot[:n]
                den[field] += 1
                counts[k][field] += 1
                if w in terms:
                    hits[field] += 1
                    found[k][field] += 1
    for label,n in (("Length",1),("Place",5)):
        rates = []
        for k in data:
            predicted = 0
            for slot,m in counts[k].items():
                if len(slot)!=n:
                    continue
                for j in (5,3,1,0):
                    if j>n:
                        continue
                    field = slot[:j]
                    train = den[field]-counts[k][field]
                    if train>=10:
                        predicted += m*(hits[field]-found[k][field])/train
                        break
            a,b = found[k][()],len(data[k])
            rates.append((1000*a/b,1000*predicted/b))
        actual,expected = [mean(r[:4])-mean(r[-4:]) for r in zip(*rates)]
        yield [label,round(actual,6),round(expected,6),round(actual-expected,6)]


def rows():
    for src,seed,data in cases():
        c = Counter(w for places in data.values() for w,_ in places)
        leaders = sorted(c,key=lambda w:(-c[w],w))[1:3]
        for key,terms in [("One",["chor"]),("Two",["chol"]),("Together",["chor","chol"]),("Leaders",leaders)]:
            for result in measure(data,terms):
                yield [src,seed,key," ".join(terms),*result]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-line-rates.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial group words rule actual expected extra".split())
        wr.writerows(data)
    for r in data[:24]:
        print(*r,sum(abs(t[-1])>=abs(r[-1]) for t in data[24:] if t[2]==r[2] and t[4]==r[4]))
