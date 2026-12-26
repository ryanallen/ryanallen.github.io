"""Compare neighboring groups of four chapters with random groups of four."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

both = importlib.import_module("plant-both")
other = both.other
endings = importlib.import_module("plant-endings")


def repeats(samples):
    assert samples.shape[-1] == 40
    return 39 - np.count_nonzero(np.diff(np.sort(samples,axis=-1),axis=-1),axis=-1).mean()


def scores(chapters, trials=500):
    chapters = [c for c in chapters if len(c)>=40]
    n = len(chapters)//4*4
    words = {}
    parts = [np.array([words.setdefault(w,len(words)) for w in c], dtype=np.int32) for c in chapters[:n]]
    rng = np.random.default_rng(567)
    order = rng.random((trials,n)).argsort(1)
    positions = rng.random((trials,n,160)).argpartition(39,axis=2)[:,:,:40]

    def draw(values):
        blocks = values.reshape(trials,n//4,160)
        return repeats(np.take_along_axis(blocks[:,:,None,:],positions.reshape(trials,n//4,4,40),axis=-1))

    for part in ("Any","Start","End"):
        if part == "Any":
            values = np.stack([w[rng.random((trials,len(w))).argpartition(39,axis=1)[:,:40]]
                               for w in parts],axis=1)
        else:
            edge = np.stack([w[:40] if part=="Start" else w[-40:] for w in parts])
            values = np.broadcast_to(edge,(trials,n,40))
        actual = repeats(values)
        near = draw(values)
        far = draw(np.take_along_axis(values,order[:,:,None],axis=1))
        yield [part,n,actual,near,far,actual-near,near-far]


def strip_head(c):
    boundary = next(i+1 for i,w in enumerate(c) if w in ("ca","cap","capi","capit","capitel"))
    assert 2<=boundary<=12
    return c[boundary:]


def rows():
    (_,latin),(_,german) = list(endings.herbals())
    for label,book in [("Latin",latin),("German",german),("Body",list(map(strip_head,german)))]:
        for row in scores(book):
            yield [label,"-",*row]
    tables, real, starts = other.long.layout()
    t, w, _ = other.warm.subset(tables, "Plants", real, starts)

    def gather(words,rule,seed):
        by = defaultdict(list)
        for (p,l,i),word in words.items():
            by[p].append(word)
        return [[rule,seed,*row] for row in scores([by[p[0]] for p in t["pages"][2:]])]

    yield from gather(w,"Voynich","-")

    def trial(pair):
        seed,rule = pair
        out = other.warm.generate(t,seed,rule,w,both.node)
        return gather(out,rule,seed)

    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,[(567000+i,rule) for i in range(12) for rule in both.rules]):
            yield from batch


if __name__ == "__main__":
    for row in scores([["x"]*40]*4,4):
        assert row[2:] == [39,39,39,0,0]
    for row in scores([list(range(i*40,(i+1)*40)) for i in range(8)],4):
        assert row[2:] == [0,0,0,0,0]
    data = list(rows())
    with (grid.ROOT / "meaning/plant-four.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed part n actual near far drop gain".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for row in data[:12]:
        print(*row[:4],np.round(row[4:],4))
    for rule in both.rules:
        for part in ("Any","Start","End"):
            a = np.array([r[4:] for r in data if r[0]==rule and r[2]==part])
            print(rule,part,a.mean(0).round(4),a[:,3:].min(0).round(4),a[:,3:].max(0).round(4))
