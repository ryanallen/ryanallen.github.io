"""Which spellings make the mixed beginnings of plant chapters repeat more?"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from math import comb

import grid
import numpy as np

four = importlib.import_module("plant-four")
other = four.other
ways = comb(160,40)
miss = np.array([comb(160-n,40)/ways for n in range(161)])


def score(entries, controls):
    chapters = [c[:40] for c in entries if len(c)>=40]
    n = len(chapters)//4*4
    words = {}
    ids = np.array([[words.setdefault(w,len(words)) for w in c] for c in chapters[:n]])
    stock = np.array(list(words))

    def effect(v):
        change = np.zeros(len(words))
        for group in v.reshape(-1,4,40):
            # A different spelling is lost whenever its copies meet.
            for row in group:
                change[np.unique(row)] += 1
            k,h = np.unique(group,return_counts=True)
            change[k] -= 4*(1-miss[h])
        return change/n

    gap = effect(ids)
    assert np.isclose(gap.sum(), np.mean([sum(four.both.prior.run.ten.contributions(g.ravel(),40).values())
                                        for g in ids.reshape(-1,4,40)])-four.repeats(ids))
    def top(sign):
        items = sorted((w for i,w in enumerate(stock) if sign*gap[i]>1e-10),
                       key=lambda w:(-sign*gap[words[w]], w))
        return ", ".join(items[:5]) or "-"

    result = [n,gap.sum(),gap[gap>0].sum(),gap[gap<0].sum(),top(1),top(-1)]
    if not controls:
        return [*result,"-","-","-","-"]
    rng = np.random.default_rng(569)
    for mode in ("Columns","All"):
        gaps = []
        for _ in range(500):
            mock = rng.permuted(ids,axis=0) if mode=="Columns" else rng.permuted(ids,axis=None)
            assert mock.shape == ids.shape
            gaps.append(effect(mock).sum())
        result.extend([str(round(float(np.mean(gaps)),5)),str(sum(g>=gap.sum()-1e-10 for g in gaps))])
    return result


def rows():
    (_,latin),(_,german) = list(four.endings.herbals())
    for label,book in [("Latin",latin),("German",german),("Body",list(map(four.strip_head,german)))]:
        row = [label,"-",*score(book,True)]
        print(row,flush=True)
        yield row
    t,w,s = other.long.layout()
    t,w,_ = other.warm.subset(t, "Plants", w, s)

    def gather(words,rule,seed):
        by = defaultdict(list)
        for (p,l,i),word in words.items():
            by[p].append(word)
        return [rule,seed,*score([by[p[0]] for p in t["pages"][2:]],rule=="Voynich")]

    row = gather(w,"Voynich","-")
    print(row,flush=True)
    yield row

    def trial(pair):
        seed,rule = pair
        out = other.warm.generate(t,seed,rule,w,four.both.node)
        return gather(out,rule,seed)

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(567000+i,rule) for i in range(12) for rule in four.both.rules])


if __name__ == "__main__":
    test = [[str(i) for i in range(40)]]*4
    assert score(test,False)[1]>0
    assert np.isclose(score([["x"]*40]*4,False)[1],0)
    data = list(rows())
    with (grid.ROOT / "meaning/plant-stock.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed n change up down plus minus fixed high mixed more".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for rule in four.both.rules:
        a = np.array([r[3] for r in data if r[0]==rule])
        print(rule, a.min(), a.max())
