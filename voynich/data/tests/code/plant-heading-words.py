"""Find the words driving repetition when plant headings are included or omitted."""
import csv
import importlib
from random import Random
import numpy as np
import grid

notes = importlib.import_module("plant-four-headings")
prior = importlib.import_module("plant-stock")


def gains(ids,n):
    chapters = len(ids)
    before = np.bincount(np.unique(ids+np.arange(chapters)[:,None]*n)%n,minlength=n)
    grouped = ids.reshape(-1,160)+np.arange(chapters//4)[:,None]*n
    cell,count = np.unique(grouped,return_counts=True)
    after = np.bincount(cell%n,weights=4*(1-prior.miss[count]),minlength=n)
    return (before-after)/chapters,before


def rows():
    pairs = [(h,b) for h,b in notes.text() if len(b)>=40][:72]
    heads,bodies = zip(*pairs)
    mixed = list(heads)
    Random(814).shuffle(mixed)
    for label,titles in [("With",heads),("Without",[[] for _ in pairs]),("Mixed",mixed)]:
        entries = [(h+b)[:40] for h,b in zip(titles,bodies)]
        words = sorted(set(w for ws in entries for w in ws))
        n = len(words)
        at = {w:i for i,w in enumerate(words)}
        ids = np.array([[at[w] for w in ws] for ws in entries])
        gain,count = gains(ids,n)
        assert np.isclose(gain.sum(),prior.score(entries,False)[1])
        rng = np.random.default_rng(817)
        for order,axis in [("Place",0),("All",None)]:
            sims = np.stack([gains(rng.permuted(ids,axis=axis),n)[0] for _ in range(499)])
            best = sims.max(axis=1)
            for w in dict.fromkeys([words[np.argmax(gain)],"accipe","herba"]):
                i = at[w]
                yield [label,order,w,int(count[i]),int(1+sum(gain>gain[i]+1e-10)),
                       *[round(x,6) for x in (gain.sum(),gain[i],sims[:,i].mean())],
                       int((sims[:,i]>=gain[i]-1e-10).sum()),int((best>=gain[i]-1e-10).sum())]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-heading-words.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule order word chapters rank total gain mixed single best".split())
        wr.writerows(data)
    for r in data:
        print(*r)
