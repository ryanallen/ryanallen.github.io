"""Where does leaf 58 sit among the complete star leaves by the third hand?

    python tools/star-leaves.py sources/corpora
"""
import collections
import csv
import grid
import numpy as np

N=5000
SIZE=300


def leaves():
    pages=collections.defaultdict(list)
    for r in grid.read_voynich():
        if r["section"]=="S" and r["hand"]=="3" and r["unit"]=="P" and not r["sequence"]:
            pages[r["page"]].extend(w for w in grid.words_of(r["body"],False) if w.isalpha())
    nums=sorted(set(int(p[1:-1]) for p in pages))
    nums=[n for n in nums if all(len(pages.get(f"f{n}{side}",[]))>=SIZE for side in "rv")]
    assert nums==[58,103,104,107,108,111,112]
    return nums,[pages[f"f{n}{side}"] for n in nums for side in "rv"]


def rows():
    rng=np.random.default_rng(471)
    nums,pages=leaves()
    totals=np.array(list(map(len,pages)))
    for pattern in ("dy","ed","al"):
        hits=np.array([sum(w.endswith("dy") if pattern=="dy" else pattern in w for w in words)
                       for words in pages])
        side=(hits/totals).reshape(-1,2)
        rates=side.mean(axis=1)
        draws=rng.hypergeometric(hits,totals-hits,SIZE,size=(N,len(hits)))
        means=draws.reshape(N,len(nums),2).mean(axis=2)/SIZE
        contrasts=(means*len(nums)-means.sum(axis=1,keepdims=True))/(len(nums)-1)
        for i,n in enumerate(nums):
            rank=sum(rates<rates[i])+1
            row=[pattern,n,*totals[2*i:2*i+2],*hits[2*i:2*i+2],*side[i],rates[i],rank,
                 *np.quantile(contrasts[:,i],[.025,.5,.975]),N,
                 sum(means[:,i]==means.min(axis=1)),sum(means[:,i]==means.max(axis=1))]
            yield row
        gap=abs(rates[0]-rates[1:].mean())
        for block in (1,5,20,100):
            tries=SIZE//block
            fake=rng.binomial(tries,rates.mean(),size=(N,len(nums),2)).mean(axis=2)/tries
            dif=np.abs(fake*len(nums)-fake.sum(axis=1,keepdims=True))/(len(nums)-1)
            yield [pattern,"Block "+str(block)]+["-"]*6+[rates.mean(),"-",
                   *np.quantile(dif[:,0],[.025,.5,.975]),N,
                   sum(dif[:,0]>=gap-1e-10),sum(dif.max(axis=1)>=gap-1e-10)]


def main():
    with (grid.ROOT/"meaning/star-leaves.tsv").open("w",encoding="utf8",newline="") as f:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("pattern leaf recto verso first second front back rate rank low mid high tries one any".split())
        for r in rows():
            out=[round(float(v),6) if isinstance(v,float) else v for v in r]
            print(*out)
            writer.writerow(out)


if __name__=="__main__":
    main()
