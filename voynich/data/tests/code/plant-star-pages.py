"""Shuffle the words across a page, counting chances to match the other sheets."""
import importlib
import csv
import numpy as np
import grid
import texts_all

chances = importlib.import_module("plant-star-chances")
test = chances.test


def one(lines,refs,rng,n):
    flat = [w for ws in lines for w in ws]
    assert len(flat)==320
    vocab = {w:i for i,w in enumerate(sorted(set(flat)))}
    allowed = np.zeros((len(vocab),len(vocab)),np.uint8)
    for i,ref in enumerate(refs):
        for x,y in ref:
            if x in vocab and y in vocab:
                allowed[vocab[x],vocab[y]] |= 1<<i
    allowed |= allowed.T.copy()
    x = np.asarray([vocab[w] for w in flat])
    y = np.vstack((x,x[rng.random((n,len(x))).argsort(axis=1)]))
    bits = np.array([i.bit_count() for i in range(8)])
    totals = np.zeros(n+1,int)
    i = 0
    for ws in lines:
        if len(ws)>1:
            a,b = np.triu_indices(len(ws),1)
            z = allowed[y[:,a+i],y[:,b+i]]
            totals += bits[np.bitwise_or.reduce(z,axis=1)]
        i += len(ws)
    return totals


def measure(pages,sheets,n=499):
    names = sorted({sheets[p] for p in pages})
    by = {s:[p for p in pages if sheets[p]==s] for s in names}
    cuts = {p:test.prior.inside.books.take(lines,320) for p,lines in pages.items()}
    refs = {s:{(x,y) for p in by[s][:3] for ws in cuts[p] for x,y in zip(ws,ws[1:])
               if x!=y and x.isalpha() and y.isalpha()} for s in names}
    rng = np.random.default_rng(867)
    ratios,counts = {},{}
    for s in names:
        others = [refs[k] for k in names if s!=k]
        total = sum(one(cuts[p],others,rng,n) for p in by[s])
        size = 3*sum(len(cuts[p]) for p in by[s])
        ratios[s] = total*100/size
        counts[s] = size,int(total[0])
    for s,r in ratios.items():
        gap = np.mean([v for k,v in ratios.items() if k!=s],axis=0)-r
        yield [s,*counts[s],round(float(r[0]),5),round(float(r[1:].mean()),5),
               round(float(gap[0]),5),round(float(gap[1:].mean()),5),
               round(float(gap[0]-gap[1:].mean()),5),int((gap[1:]>=gap[0]).sum())]


def rows():
    with (grid.ROOT/"meaning/plant-star-chances.tsv").open(encoding="utf8") as f:
        check = {(r["source"],int(r["run"]),r["sheet"]):(int(r["lines"]),int(r["chances"]))
                 for r in csv.DictReader(f,delimiter="\t")}
    sheets = {r["page"]:r["sheet"] for r in texts_all.R}
    for src,num,pages in test.prior.writer.samples(range(870000,873200,100)):
        for row in measure(pages,sheets):
            assert tuple(row[1:3])==check[src,num,row[0]]
            yield [src,num,*row]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-pages.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run sheet lines chances rate expected gap estimate rest high".split())
        wr.writerows(data)
    for r in data[:12]:
        print(*r,*[len({q[1] for q in data if q[1] and q[j]>=r[j]}) for j in (-3,-2)])
