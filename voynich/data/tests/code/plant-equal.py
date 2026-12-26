"""Start with forty words on each page before redistributing them."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

four = importlib.import_module("plant-four")
both = four.both
other = both.other


def selector(words, pages, trials=500):
    rng = np.random.default_rng(568)
    by = defaultdict(list)
    for key in words:
        by[key[0]].append(key)
    keys, offsets = [], []
    group = defaultdict(list)
    for i,(p, sheet) in enumerate(pages):
        positions = rng.random((trials,len(by[p]))).argpartition(39,axis=1)[:,:40]
        offsets.append(len(keys)+positions)
        keys.extend(by[p])
        group[i//39,sheet].extend(range(i*40,(i+1)*40))
    raw = np.concatenate(offsets,axis=1)
    within = raw.copy()
    pooled = raw.copy()

    def shuffle(dest, cols):
        dest[:,cols] = np.take_along_axis(raw[:,cols],rng.random((trials,len(cols))).argsort(1),axis=1)

    for cols in group.values():
        shuffle(within, cols)
    for i in [0,1560]:
        shuffle(pooled, list(range(i,i+1560)))
    for matrix in [within,pooled]:
        for start in (0,1560):
            cut = slice(start,start+1560)
            assert np.array_equal(np.sort(raw[:,cut],axis=1),np.sort(matrix[:,cut],axis=1))

    def score(data):
        spells = {}
        x = np.array([spells.setdefault(data[k],len(spells)) for k in keys],dtype=np.int32)
        a,b,c,d,e,f = [four.repeats(x[order[:,i:i+1560]].reshape(trials,39,40))
                       for order in [raw,within,pooled] for i in (0,1560)]
        return [(a+b-c-d)/2,(c+d-e-f)/2,(a+b)/2]
    return score


def rows():
    t, w, s = other.long.layout()
    t, w, s = other.warm.subset(t, "Plants", w, s)
    pages = [(p[0],p[1]) for p in t["pages"][2:]]
    check = selector(w,pages)
    assert check(dict.fromkeys(w,"x")) == [0,0,39]
    with (grid.ROOT/"meaning/plant-both.tsv").open(encoding="utf8") as f:
        prior = {(r["rule"],r["seed"]):[float(r[k]) for k in ["page","sheet","total"]]
                 for r in csv.DictReader(f,delimiter="\t")}

    def measure(rule,seed,words):
        before = prior[rule,str(seed)]
        now = check(words)
        assert abs(before[2]-now[2]) < .1
        return [rule, seed, *before, *now, *(np.array(now)-before)]
    yield measure("Book","-",w)

    def trial(pair):
        seed,rule = pair
        out = other.warm.generate(t,seed,rule,w,both.node)
        return measure(rule,seed,out)

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(566000+i,rule) for i in range(24) for rule in both.rules])


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/plant-equal.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed oldp olds old page sheet total p s t".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print(data[0])
    v = {rule: np.array([r[2:] for r in data if r[0]==rule]) for rule in both.rules}
    for r,x in v.items():
        print(r,np.median(x,axis=0).round(4),(abs(x[:,6:])>.05).sum(0))
        print("Sheet closer",(abs(v["Sheet"][:,:6]-data[0][2:8])<abs(x[:,:6]-data[0][2:8])).sum(0))
