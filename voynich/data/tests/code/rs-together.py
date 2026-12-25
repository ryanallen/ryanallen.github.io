"""How often can the two endings be compared on the very same page?

    python tools/rs-together.py sources/corpora
"""
from collections import Counter
import csv
import importlib
import random
from statistics import mean
import grid

foot=importlib.import_module("rs-foot")


def count(a,b):
    return sum((Counter(a)&Counter(b)).values())


def test(h,rng,seen):
    paired=new=total=words=0
    trials=[0]*10000
    for (hand,w),v in sorted(foot.by.items()):
        if hand!=h or not v["r"] or not v["s"]:
            continue
        a,b=([x[0] for x in v[j]] for j in "rs")
        if not set(a).isdisjoint(b):
            words+=1
        total+=min(len(a),len(b))
        paired+=count(a,b)
        new+=count(*[[x[0] for x in v[j] if x not in seen] for j in "rs"])
        both=a+b
        for i in range(len(trials)):
            rng.shuffle(both)
            trials[i]+=count(both[:len(a)],both[len(a):])
    return [h,total,words,paired,new,f"{mean(trials):.4f}",sum(n>=paired for n in trials),
            sum(n<=paired for n in trials)]


def main():
    assert count([1,1,2],[1,3,3,3])==1
    _,seen=foot.sample()
    rng=random.Random(240)
    out=[test(h,rng,set(seen)) for h in "123"]
    print(*out,sep="\n")
    with (grid.ROOT/"meaning/rs-together.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("hand total words together unseen expected high low".split())
        w.writerows(out)


if __name__=="__main__":
    main()
