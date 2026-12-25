"""Hold the number of each ending on every page fixed before simulated errors.

    python tools/rs-fixed.py sources/corpora

Each feasible assignment of one ending per stem on a page is equally likely.
A stem here is simply the letters before the final r or s.
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import numpy as np

noise=importlib.import_module("rs-noise")
tries=10000


def assign(sizes,n,rng):
    ways=np.zeros((len(sizes)+1,n+1),dtype=np.int64)
    ways[0,0]=1
    assert len(sizes)<60
    for j,size in enumerate(sizes):
        ways[j+1]=ways[j]
        if size<=n:
            ways[j+1,size:]+=ways[j,:-size]
    assert ways[-1,n]>0
    left=np.full(tries,n)
    mask=np.zeros((tries,len(sizes)),dtype=bool)
    for j in reversed(range(len(sizes))):
        v=rng.integers(ways[j+1,left])
        mask[:,j]=v>=ways[j,left]
        left-=mask[:,j]*sizes[j]
    assert np.all(left==0)
    return mask


def main():
    slots=list(noise.rs.locations())
    rates=noise.rates(slots)
    pages=defaultdict(list)
    for p,k,i,h,a,b,c in slots:
        pages[p].append((a,b,c))
    rng=np.random.default_rng(333)
    results=defaultdict(lambda:np.zeros(tries,dtype=np.int64))
    observed=[]
    for p,ws in sorted(pages.items()):
        n=sum(a[-1]=="s" for a,b,c in ws)
        parts=Counter(a[:-1] for a,b,c in ws)
        sizes=np.array(list(parts.values()))
        col=np.repeat(np.arange(len(sizes)),sizes)
        starts=np.cumsum(sizes)-sizes
        flags=assign(sizes,n,rng)
        fixed=flags[:,col]
        assert np.all(fixed.sum(axis=1)==n)
        mixed=rng.permuted(np.tile(np.arange(len(ws))<n,(tries,1)),axis=1)
        counts=[noise.pair_counts(group) for group in zip(*ws)]
        if not sum(counts[0]):
            continue
        observed.append((p,sum(counts[0]),*[r[-1] for r in counts]))
        for model,base in (("Fixed",fixed),("Shuffled",mixed)):
            for errors in ("None","Both","Either"):
                j=("None","Both","Either").index(errors)
                for mode in (("None",) if not j else ("Individual","Together")):
                    if not j:
                        after=base
                    else:
                        r,s=[a[j]/a[0] for a in rates]
                        threshold=np.where(base,s,r)
                        draw=rng.random(base.shape) if mode=="Individual" else rng.random(flags.shape)[:,col]
                        after=base^(draw<threshold)
                    hits=np.add.reduceat(after,starts,axis=1)
                    results[model,errors,mode]+=(hits*(sizes-hits)).sum(axis=1)
    assert sum(r[1] for r in observed)==509 and sum(r[2] for r in observed)==31
    print(sorted(observed,key=lambda v:-v[2])[:6])
    print(sorted(observed,key=lambda v:-v[1])[:5])
    print("Pages with changes",sum(len(set(r[2:]))>1 for r in observed))
    rows=[]
    for key,nums in results.items():
        low,mid,high=np.quantile(nums,[.025,.5,.975],method="inverted_cdf")
        rows.append([*key,tries,round(nums.mean(),4),low,mid,high,*[int((nums>=n).sum()) for n in (28,29,31)]])
        print(*rows[-1])
        if key[0]=="Fixed" and key[-1]!="Individual":
            assert not nums.any()
    with (grid.ROOT/"meaning/rs-fixed.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("model rate errors trials average low middle high reference takahashi zl".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
