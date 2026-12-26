"""Try all leaf pairings with the observed numbers of available page sides."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from itertools import combinations,permutations,product
from statistics import mean

import grid

first = importlib.import_module("star-first")
even = first.even


def arrangements(sheets):
    leaves = {p[:-1]:sorted(q for q in sheets if q[:-1]==p[:-1]) for p in sorted(sheets)}
    one = [l for l in leaves if len(leaves[l])==1]
    two = [l for l in leaves if len(leaves[l])==2]
    assert len(one)==2 and len(two)==6
    actual = tuple(sorted(tuple(sorted({p[:-1] for p in sheets if sheets[p]==s})) for s in set(sheets.values())))
    choices = []
    for a,b in permutations(two,2):
        c,*rest = [l for l in two if l not in (a,b)]
        for d in rest:
            e,f = [l for l in rest if l!=d]
            edges = [(one[0],a),(one[1],b),(c,d),(e,f)]
            choices.append(tuple(sorted(tuple(sorted(pair)) for pair in edges)))
    assert len(set(choices))==len(choices)==90 and actual in choices
    assert actual==(("f103","f116"),("f104","f115"),("f107","f112"),("f108","f111"))
    return leaves,actual,choices


def rows():
    fake = even.draw.match.fake
    sheets,_,trial = fake.context()
    leaves,actual,choices = arrangements(sheets)
    def words(pages):
        return {p:[w for _,_,a in pages[p] for w in a] for p in sorted(sheets)}
    def measure(pages):
        pairs = first.pairs(pages)
        edges = {(a,b):mean(pairs[x,y] for x,y in product(leaves[a],leaves[b])) for a,b in combinations(leaves,2)}
        def score(g):
            values = [edges[k] for k in g]
            return mean(values),max(values)
        avg,top = score(actual)
        alternatives = [score(g) for g in choices]
        high = max(choices,key=lambda g:score(g)[0])
        return [*[round(v,7) for v in [*(edges[k] for k in actual),avg,top,score(high)[0]]],
                sum(a>=avg-1e-10 for a,b in alternatives),sum(b>=top-1e-10 for a,b in alternatives),
                " ".join(a[1:]+"-"+b[1:] for a,b in high)]
    for name,space,pages,_,_ in fake.sites.sources():
        yield [name,space,0,*measure(words(pages))]
    real = words(trial(("Book",0)))
    for seed in range(686000,686099):
        yield ["Mixed","Closed",seed,*measure(even.mix(real,seed))]
    def run(job):
        return [job[0],"Closed",job[1],*measure(words(trial(job)))]
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,[(mode,684000+100*j) for j in range(16) for mode in ("Shared","Separate")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-folds.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed t1 t2 t5 t6 average high best rank top arrangement".split())
        wr.writerows(data)
    for r in data[:6]:
        print(*r)
    for name in ["Mixed","Shared","Separate"]:
        subset = [r for r in data if r[0]==name]
        print(name,len(subset),[sum(r[i]>=data[0][i] for r in subset) for i in (7,8)],
              [sum(r[i]<=data[0][i] for r in subset) for i in (10,11)],
              [mean(r[i] for r in subset) for i in (7,8,10,11)])
