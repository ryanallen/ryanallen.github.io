"""Measure the common vocabulary and the reach of words on plant layouts."""
from collections import Counter,defaultdict
import csv
import importlib
from statistics import mean,median
import grid

test = importlib.import_module("plant-leaf-search")
edge = test.edge


def measure(source,start,pages):
    hist = defaultdict(list)
    doubles = pairs = 0
    for ws in pages.values():
        for w,n in Counter(ws).items():
            hist[w].append(n)
        doubles += sum(a==b for a,b in zip(ws,ws[1:]))
        pairs += len(ws)-1
    totals = {w:sum(v) for w,v in hist.items()}
    total = sum(totals.values())
    for cut in (10,15,20,25,30,40,50):
        sub = [v for w,v in hist.items() if totals[w]>=cut]
        uses = sum(sum(v) for v in sub)
        reach = sum(map(len,sub))
        yield [source,start,cut,total,len(hist),max(totals.values()),round(100*max(totals.values())/total,5),
               len(sub),sum(len(v)>=8 for v in sub),uses,uses-reach,round(100*(uses-reach)/uses,5),
               median(map(len,sub)),round(mean(sum(v)**2/sum(a*a for a in v) for v in sub),5),
               doubles,pairs]


def rows():
    for source,pages,*_ in test.size.sample():
        yield from measure(source,0,pages)
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    real = edge.words(w,labels)
    for seed in range(780000,782400,100):
        pages = edge.words(edge.warm.generate(t,seed,"Usual",w,edge.made.code),labels)
        assert list(map(len,pages.values()))==list(map(len,real.values()))
        yield from measure("Fake",seed,pages)


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-word-counts.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial cut words types high share common spread uses repeat percent middle reach doubles pairs".split())
        wr.writerows(data)
    for cut in (10,15,20,25,30,40,50):
        copies = [r for r in data if r[2]==cut and r[0]!="Fake"]
        fakes = [r for r in data if r[2]==cut and r[0]=="Fake"]
        print(cut,[r[8] for r in copies],min(r[8] for r in fakes),median(r[8] for r in fakes),
              max(r[8] for r in fakes),sum(r[8]>copies[0][8] for r in fakes))
        if cut==20:
            for r in copies:
                print(*r)
            print([median(r[i] for r in fakes) for i in range(3,16)])
