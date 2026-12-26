"""Try edge-preserving swaps in all readings and freshly generated text."""
import csv
import importlib
import grid

edges = importlib.import_module("plant-star-edges")
fake = edges.fake


def samples():
    for src,data in fake.made.cross.readings():
        yield src,0,data
    for num,data in fake.made.samples(range(858000,860400,100)):
        yield "Fake",num,data


def rows():
    for src,num,data in samples():
        a,b = fake.pools(data)
        source = edges.agree.sample(a,None)
        for rule in ("Usual","Both"):
            r = edges.check(source,list(edges.constrain(b,rule)),199)
            yield [src,num,rule,*r,round(100*(r[3]-r[5])/r[0],5)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-fixed.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run rule lines movable changed hits active expected high extra".split())
        wr.writerows(data)
    for r in data[:6]:
        print(*r,sum(q[-1]>=r[-1] for q in data[6:] if q[2]==r[2]))
    for sub in (data[6::2],data[7::2]):
        print(sum(q[-2]<=9 for q in sub),sum(q[-1]>0 for q in sub),max(q[-1] for q in sub))
    print(sum(x[-1]*y[-1]<0 for x,y in zip(data[6::2],data[7::2])))
