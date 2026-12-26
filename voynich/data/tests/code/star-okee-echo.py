"""Compare repeated endings before a word starting with qo."""
from collections import Counter,defaultdict
import csv
from fractions import Fraction
import importlib
from random import Random

import grid

which = importlib.import_module("star-okee-which")
prior = which.prior
made = prior.made


def cases(events):
    for e in events:
        word = e[6]
        if not word.isalpha() or not word.startswith("qo") or "ee" not in word:
            continue
        i = word.index("ee")+2
        if word[i:] in ("dy","y"):
            yield e[0],e[1],e[2],word[:i],int(word[i:]=="dy")


def score(data,rng):
    groups = defaultdict(list)
    for i,(s,x,*_) in enumerate(data):
        groups[s,x].append(i)
    expected = Counter()
    y = [r[2] for r in data]
    pools = []
    for group in groups.values():
        p = Fraction(sum(y[i] for i in group),len(group))
        for i in group:
            expected[data[i][3]] += p if data[i][4] else 1-p
        if 0<p<1:
            pools.append(group)
    keys = sorted(expected)
    def evaluate(v):
        hits = Counter(x for (_,_,_,x,t),a in zip(data,v,strict=True) if t==a)
        return sum(hits.values()),hits["qokee"],max((round(hits[x]-float(expected[x]),9) for x in keys),default=0)
    total,num,_ = evaluate(y)
    target = round(num-float(expected["qokee"]),9)
    full = single = anyhit = 0
    for _ in range(999):
        other = y.copy()
        for g in pools:
            vals = [y[i] for i in g]
            rng.shuffle(vals)
            for i,v in zip(g,vals,strict=True):
                other[i] = v
        alln,b,best = evaluate(other)
        full += alln>=total
        single += b>=num
        anyhit += best>=target
    count = sum(r[3]=="qokee" for r in data)
    return [len(data),total,round(float(sum(expected.values())),8),full,len(keys),count,num,
            round(float(expected["qokee"]),8),single if count else -1,anyhit if count else -1,
            sum(map(len,pools))]


def samples():
    yield from ((name,0,events) for name,events in which.samples())
    trial,sheets,bath = made.context()
    for r in grid.read_tsv(grid.ROOT/"meaning/star-bath-fake.tsv"):
        if r["rule"]=="Usual":
            seed = int(r["seed"])
            pages = trial(seed,"Usual")
            assert list(map(str,made.report(pages,sheets,bath)))==list(r.values())[2:]
            events = list(prior.places(pages,sheets))
            yield "Usual",seed,which.readers.filtered(events,"Apart")


def rows():
    rng = Random(767)
    for label,seed,events in samples():
        pairs = list(cases(events))
        for mode in ("All","Different"):
            use = [r for r in pairs if mode=="All" or r[1]!=r[3][1:]]
            yield [label,seed,mode,*score(use,rng)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-echo.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("copy seed mode pairs match mean full choices count hits expected single any movable".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[0]!="Usual":
            print(*r)
        if r[0]=="ZL":
            fake = [v for v in data if v[0]=="Usual" and v[2]==r[2]]
            print(len(fake),"rate",sum(v[4]*r[3]>=r[4]*v[3] for v in fake),
                  "excess",sum(v[4]-v[5]>=r[4]-r[5] for v in fake),
                  "qokee",sum(v[9]-v[10]>=r[9]-r[10] for v in fake))
