"""Transfer between different Middle High German files on the same line mixes."""
import csv
import importlib
import numpy as np
import grid

books = importlib.import_module("plant-star-books")
fake = books.fake


def rows():
    sources,targets = {},{}
    for kind,name,groups in books.rem():
        a,targets[name] = fake.pools(groups)
        sources[name] = fake.agree.sample(a,None)
    assert len(sources)==20
    for dest,b in targets.items():
        rng = np.random.default_rng(858)
        known = {}
        for k,d in enumerate(sources.values()):
            for pair in d:
                known[pair] = known.get(pair,0) | (1<<k)
        hits = np.zeros((len(sources),200),int)
        bits = (1<<np.arange(len(sources)))[:,None]
        for ws,positions,groups in b:
            table = np.array([[known.get((x,y),0) for y in ws] for x in ws])
            arr = np.tile(np.arange(len(ws)),(200,1))
            for g in groups:
                arr[1:,g] = arr[0,g][rng.random((199,len(g))).argsort(axis=1)]
            j = np.array(positions)
            combined = np.bitwise_or.reduce(table[arr[:,j],arr[:,j+1]],axis=1)
            hits += (bits & combined)!=0
        target = fake.agree.sample(b,None)
        vals = []
        for (src,d),h in zip(sources.items(),hits):
            assert h[0]==len(fake.way.lines(set(d),target))
            vals.append([src,dest,len(d),len(d.keys()&target.keys()),len(b),int(h[0]),
                         round(float(h[1:].mean()),4),round(float(100*(h[0]-h[1:].mean())/len(b)),5),
                         int((h[1:]>=h[0]).sum())])
        mid = sorted([r for r in vals if r[0]!=dest],key=lambda r:r[7])[9]
        for r in vals:
            yield ["Self" if r[0]==dest else "Middle" if r is mid else "Other",*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-across.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind source target pairs shared lines hits expected extra high".split())
        wr.writerows(data)
    for key in ("Self","Middle"):
        sub = [r for r in data if r[0]==key]
        print(key,len(sub),sum(r[-1]<=9 for r in sub),sorted(r[-2] for r in sub))
        print(*next(r for r in sub if r[2]=="M302-G1"))
