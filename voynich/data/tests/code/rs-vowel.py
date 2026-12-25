"""Which letters precede both endings of an otherwise identical spelling?

    python tools/rs-vowel.py sources/corpora

Compare whole pages, equal-sized sets on each page, and shuffled endings
conditional on the penultimate letter. Count each repeated spelling once.
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import numpy as np
import random

noise=importlib.import_module("rs-noise")
tries=2000


def books():
    pages=defaultdict(list)
    for p,k,i,h,a,b,c in noise.rs.locations():
        if a==b==c:
            pages[p].append(a)
    yield "Three copies",list(pages.values())
    rng=random.Random(336)
    for label in ("Equal chance","Favors os"):
        data=[]
        for page in pages.values():
            data.append([w[:-1]+("s" if rng.random()<(.15 if label=="Equal chance" else .3 if w[-2]=="o" else .01)
                                 else "r") for w in page])
        yield label,data
    for label,data in noise.texts([]):
        if label.startswith("German"):
            yield label,data


def shuffled(x,pools,rng):
    out=np.tile(x,(tries,1))
    for v in pools.values():
        if len(v)>1 and x[v].any() and not x[v].all():
            out[:,v]=rng.permuted(out[:,v],axis=1)
    return out


def experiment(pages):
    rng=np.random.default_rng(336)
    labels=sorted({w[-2] for page in pages for w in page})
    totals=Counter()
    observed=Counter()
    counts=Counter()
    models=("Page","Page and size","Page and letter")
    changes={key:np.zeros((tries,len(labels)),dtype=int) for key in models}
    for page in pages:
        groups=defaultdict(list)
        letters=defaultdict(list)
        for i,w in enumerate(page):
            letters[w[-2]].append(i)
            counts[w[-2:]]+=1
            groups[w[:-1]].append(i)
        repeat=[(k,v) for k,v in groups.items() if len(v)>1]
        if not repeat:
            continue
        original=np.array([w[-1]=="s" for w in page])
        flags=[]
        sizes=defaultdict(list)
        for j,(stem,v) in enumerate(repeat):
            totals[stem[-1]]+=1
            mixed=bool(original[v].any() and not original[v].all())
            observed[stem[-1]]+=int(mixed)
            flags.append(mixed)
            sizes[len(v)].append(j)
        if not original.any() or original.all():
            continue
        same=shuffled(np.array(flags),sizes,rng)
        arrays=[shuffled(original,{"all":list(range(len(page)))},rng),shuffled(original,letters,rng)]
        for j,(stem,v) in enumerate(repeat):
            idx=labels.index(stem[-1])
            changes[models[1]][:,idx]+=same[:,j]
            for model,array in zip((models[0],models[2]),arrays):
                a=array[:,v]
                changes[model][:,idx]+=a.any(axis=1)&~a.all(axis=1)
    for model,scores in changes.items():
        best=scores.max(axis=1)
        for j,letter in enumerate(labels):
            if not totals[letter]:
                continue
            current=scores[:,j]
            yield [model,letter,counts[letter+"r"],counts[letter+"s"],totals[letter],observed[letter],
                   round(current.mean(),4),int(sum(current>=observed[letter])),int(sum(best>=observed[letter])),
                   sum(observed.values()),round(scores.sum(axis=1).mean(),4)]


def main():
    rows=[]
    for label,pages in books():
        data=[[label,*r] for r in experiment(pages)]
        rows+=data
        for r in data:
            if label=="Three copies" or r[2]=="o":
                print(*r,flush=True)
        if label=="Three copies":
            assert sum(r[5] for r in data if r[1]=="Page")==208 and data[0][-2]==18
    with (grid.ROOT/"meaning/rs-vowel.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book rule letter r s groups mixed expected high any total average".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
