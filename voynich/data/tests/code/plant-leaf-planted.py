"""Measure recovery of a planted word on randomly paired drawings and pages."""
import csv
import importlib
import numpy as np
import grid

test = importlib.import_module("plant-leaf-search")


def rows():
    source,pages,names,plants,g = next(test.size.sample())
    _,labels = test.edge.groups(names,plants)
    assert source=="ZL"
    x = test.features(pages,plants,labels)
    words = [w for w in test.choices(pages) if w!="cheor"]
    assert len(words)==34
    # Each page has room to insert the test word twice without losing a competing word.
    free = [[i for i,w in enumerate(ws) if w not in words] for ws in pages.values()]
    assert min(map(len,free))>=2
    groups = [[list(pages).index(p) for p in ps] for ps in g.values()]
    n = len(pages)
    rng = np.random.default_rng(777)
    ref = test.shuffles(n,groups)[1:]
    baseline = test.search(pages,words,x,groups,ref)[0].max(axis=(1,2))
    for k in (None,10,12,14,15,16):
        wins = passed = any_pass = 0
        for _ in range(10):
            b = 50
            actual = np.tile(np.arange(n),(b,1))
            for block in groups:
                actual[:,block] = np.asarray(block)[rng.random((b,len(block))).argsort(axis=1)]
            wrong = test.search(pages,words,x,groups,actual)[0].max(axis=(1,2))
            # The new column records presence. Repeat six times to pass the frequency cutoff.
            present = {p:set() for p in pages}
            for j,order in enumerate(actual):
                if k is None:
                    chosen = rng.choice(n,16,replace=False)
                else:
                    smooth = x[order,0]
                    chosen = np.r_[rng.choice(np.flatnonzero(smooth),k,replace=False),
                                   rng.choice(np.flatnonzero(1-smooth),16-k,replace=False)]
                places = [(p,free[p][0]) for p in chosen]+[(p,free[p][1]) for p in chosen[:6]]
                assert len(set(places))==22
                for p,_ in places:
                    present[list(pages)[p]].add(j)
            scores = test.search(present,list(range(b)),x,groups,np.vstack((actual,ref)))[0]
            rank = scores[np.arange(b),:,np.arange(b)]
            clean = rank[:,0]>np.maximum(wrong,rank[:,1:].max(axis=1))
            null = np.maximum(baseline[:,None],scores[b:].max(axis=1))
            best = np.maximum(wrong,rank.max(axis=1))
            ok = (null>=best).sum(axis=0)<250
            wins += int(clean.sum())
            passed += int((clean & ok).sum())
            any_pass += int(ok.sum())
        yield ["Random" if k is None else str(k),500,wins,passed,any_pass]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-leaf-planted.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("smooth tries first passed any".split())
        wr.writerows(data)
    for r in data:
        print(*r)
