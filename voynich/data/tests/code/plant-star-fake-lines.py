"""Ask whether pairs on one side reach extra lines on the other, including in fakes."""
import csv
import importlib
import numpy as np
import grid

made = importlib.import_module("plant-star-writer")
way = importlib.import_module("plant-star-way")
agree = way.agree


def pools(data):
    out = []
    for lines in data:
        d = {"IT":{"p."+str(i):ws for i,ws in enumerate(lines)}}
        out.append(agree.prepare(d,{"p"},False)[0])
    return out


def evaluate(words,pool,n,rng):
    vocab = sorted({w for ws,_,_ in pool for w in ws})
    ix = {w:i for i,w in enumerate(vocab)}
    m = len(vocab)
    accepted = np.zeros((m,m),bool)
    for a,b in words:
        if a in ix and b in ix:
            accepted[ix[a],ix[b]] = True
    hits = np.zeros(n+1,int)
    for ws,positions,groups in pool:
        arr = np.tile(np.asarray([ix[w] for w in ws]),(n+1,1))
        for g in groups:
            arr[1:,g] = arr[0,g][rng.random((n,len(g))).argsort(axis=1)]
        j = np.array(positions)
        hits += accepted[arr[:,j],arr[:,j+1]].any(axis=1)
    assert hits[0]==len(way.lines(set(words),agree.sample(pool,None)))
    return [len(pool),int(hits[0]),round(float(hits[1:].mean()),4),
            round(float(100*(hits[0]-hits[1:].mean())/len(pool)),5),int((hits[1:]>=hits[0]).sum())]


def samples():
    for src,data in made.cross.readings():
        yield src,0,data
    for seed,data in made.samples(range(855000,857400,100)):
        yield "Fake",seed,data


def rows():
    for src,num,data in samples():
        groups = pools(data)
        for s,section in enumerate(("Plants","Stars")):
            words = agree.sample(groups[s],None)
            yield [src,num,section,len(words),*evaluate(words,groups[1-s],199,np.random.default_rng(855+s))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-fake-lines.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run section pairs lines hits expected extra high".split())
        wr.writerows(data)
    for a,b in zip(data[:6:2],data[1:6:2]):
        print(a,b)
        print(sum(x[-2]>=a[-2] and y[-2]>=b[-2] for x,y in zip(data[6::2],data[7::2])))
    print("at most nine",sum(r[-1]<=9 for r in data[6::2]),sum(r[-1]<=9 for r in data[7::2]),
          sum(x[-1]<=9 and y[-1]<=9 for x,y in zip(data[6::2],data[7::2])))
