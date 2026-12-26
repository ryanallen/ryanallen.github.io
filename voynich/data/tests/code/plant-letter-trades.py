"""Hold exact repetitions in place when comparing variation between entries."""
import importlib
import csv
from collections import Counter, defaultdict
import numpy as np
import grid

prior = importlib.import_module("plant-book-reach")


def test(entries):
    assert len(entries)==60 and all(len(ws)==40 for ws in entries)
    words = [w for ws in entries for w in ws]
    counts = Counter(c for w in words for c in set(w) if c.isalpha())
    letters = sorted(c for c,v in counts.items() if 120<=v<=2280)
    freq = Counter(words)
    types = sorted(freq)
    rows = {w:i for i,w in enumerate(types)}
    positions = np.array([rows[w] for w in words])
    x = np.array([[c in w for c in letters] for w in types],dtype=np.int8)
    def spread(ix):
        return x[ix[positions]].reshape(60,40,-1).sum(axis=1,dtype=np.int32).std(axis=0)
    v = spread(np.arange(len(types)))
    totals = np.array([freq[w] for w in types])
    for label in ("Uses","Length"):
        rng = np.random.default_rng(804)
        bins = defaultdict(list)
        for i,w in enumerate(types):
            bins[(freq[w],len(w) if label=="Length" else 0)].append(i)
        moves = [np.array(ids) for ids in bins.values() if len(ids)>1]
        eligible = int(totals[np.concatenate(moves)].sum())
        ix = np.tile(np.arange(len(types)),(499,1))
        for ids in moves:
            ix[:,ids] = ids[rng.random((len(ix),len(ids))).argsort(axis=1)]
        assert (totals[ix]==totals).all()
        if label=="Length":
            lengths = np.array(list(map(len,types)))
            assert (lengths[ix]==lengths).all()
        mixed = np.array([spread(row) for row in ix])
        for kind,fn in (("Top",np.max),("Middle",np.median)):
            real = fn(v)
            sims = fn(mixed,axis=1)
            yield [label,kind,eligible,*[round(val,6) for val in (real,sims.mean(),real-sims.mean())],
                   int((sims>=real-1e-9).sum())]


def rows():
    for src,seed,entries in prior.books():
        for part,sl in [("Start",slice(40)),("End",slice(-40,None))]:
            for r in test([ws[sl] for ws in entries]):
                yield [src,seed,part,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-trades.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial part rule test eligible real mixed extra matches".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and (r[4]=="Middle" or r[0]=="ZL"):
            others = [t[8] for t in data if t[1] and t[2:5]==r[2:5]]
            print(*r,round(np.mean(others),4),sum(z>=r[8] for z in others))
