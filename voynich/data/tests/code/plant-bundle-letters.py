"""Compare every frequent typed letter across the first and last bundles."""
from collections import Counter,defaultdict
from itertools import combinations
import csv
import importlib
import numpy as np
import grid

prior = importlib.import_module("plant-bundle-order")


def leaders(pages,bundles):
    words = prior.test.choices(pages)[:35]
    if len(words)<35:
        c = Counter(w for ws in pages.values() for w in set(ws))
        words.extend(sorted(set(c)-set(words),key=lambda w:(-c[w],w))[:35-len(words)])
    n = np.array([sum(c.values()) for c in bundles])
    x = np.array([[c[w] for w in words] for c in bundles])
    i,j = np.triu_indices(9,1)
    scores = np.sign(x[i]*n[j,None]-x[j]*n[i,None]).sum(axis=0)
    return [words[k] for k in np.argsort(-abs(scores),kind="stable")[:7]]


def rows():
    choices = []
    for left in combinations(range(9),4):
        for held in sorted(set(range(9))-set(left)):
            choices.append([1 if i in left else 0 if i==held else -1 for i in range(9)])
    a = np.array(choices)/4
    assert len(a)==630 and a[0].tolist()==[.25]*4+[0.]+[-.25]*4
    seven = "otchy chor cthy shor chy chaiin sho".split()
    for src,seed,pages,names in prior.prior.inputs():
        groups = defaultdict(Counter)
        for p,ws in pages.items():
            groups[names[p][0]].update(ws)
        assert "".join(groups)=="ABCDEFGOQ"
        bundles = list(groups.values())
        total = sum(bundles,Counter())
        n = sum(total.values())
        freq = Counter(c for w,m in total.items() for c in set(w) for _ in range(m))
        letters = sorted(c for c,v in freq.items() if .05*n<=v<=.95*n)
        drop = leaders(pages,bundles) if seed else seven
        if src=="ZL":
            assert leaders(pages,bundles)==seven
        for label,omit in [("All",set()),("Less",set(drop))]:
            for kind in ("Uses","Spellings"):
                v = []
                for c in bundles:
                    words = {w:m if kind=="Uses" else 1 for w,m in c.items() if w not in omit}
                    v.append([100*sum(m for w,m in words.items() if letter in w)/sum(words.values())
                              for letter in letters])
                v = np.array(v)
                delta = a @ v
                most = abs(delta).max(axis=1)
                for rank,i in enumerate(np.argsort(-abs(delta[0]),kind="stable"),1):
                    if seed and rank!=1 and letters[i]!="h":
                        continue
                    gap = abs(delta[0,i])
                    yield [src,seed,label,kind,len(letters),rank,letters[i],
                           *[round(y,5) for y in (v[:4,i].mean(),v[-4:,i].mean(),delta[0,i])],
                           int((abs(delta[:,i])>=gap-1e-9).sum()),int((most>=gap-1e-9).sum()),
                           " ".join(drop) if omit else "-"]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-bundle-letters.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial group count choices rank letter early late gap single best omit".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and (r[6]=="h" or r[5]==1):
            print(*r[:12],sum(t[1]>0 and t[2:4]==r[2:4] and t[5]==1 and abs(t[9])>=abs(r[9]) for t in data))
