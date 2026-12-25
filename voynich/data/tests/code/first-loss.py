"""Follow each spelling that only started lines through the added breaks.

    python tools/first-loss.py sources/corpora SCRATCH
"""
import csv
from collections import Counter
import importlib
from pathlib import Path
import sys
import numpy as np
import grid
fc=importlib.import_module("first-cuts")
swap=fc.swap


def compare(old,pages,freq,show=False):
    _,eligible,seen,where=swap.prepare(pages,freq)
    inside=Counter(w for lines in pages.values() for l,start,words in lines for w in words[1:])
    info=Counter()
    for w in sorted(old):
        if inside[w]:
            info["inside"]+=1
        elif freq[w]<3:
            info["few"]+=1
        elif freq[w]>5:
            info["many"]+=1
        elif len(where[w])<2:
            info["one"]+=1
        else:
            assert w in seen
            info["same"]+=1
        if show:
            print(w,freq[w],len(where[w]),inside[w],w in seen)
    if show:
        print("New",seen-old)
    return [len(old),info["same"],info["inside"],info["few"],info["many"],info["one"],
            len(seen-old),len(seen)]


def main():
    count,cuts=fc.rates()
    rng=np.random.default_rng(281)
    expected=grid.read_tsv(grid.ROOT/"meaning/first-cuts.tsv")
    rows=[]
    for tag,name,(by,freq) in swap.sources(Path(sys.argv[2])):
        if tag in ("IT","RF") or name=="Split":
            continue
        old=swap.prepare(by,freq)[2]
        if tag=="ZL":
            rows.append([tag,"Actual","ZL gaps",*compare(old,*fc.nb.read(grid.read_voynich(),True),show=True)])
        for trial in range(48 if tag=="ZL" else 1):
            detail=[]
            scores=fc.change(by,count,cuts,rng,detail)
            for (method,*scores1),(pages,f) in zip(scores,detail):
                ref=expected[len(rows)-1]
                assert [tag,method]==[ref["text"],ref["method"]]
                assert scores1==[int(ref[k]) for k in ["first","other","after","new"]]
                stats=compare(old,pages,f)
                assert stats[0]==int(ref["old"]) and stats[-1]==scores1[-1]
                rows.append([tag,trial+1 if tag=="ZL" else name,method,*stats])
    for real in (True,False):
        for mode in ("Random","By signs"):
            sub=[r[3:] for r in rows if (r[0]=="ZL")==real and r[2]==mode]
            print(real,mode,len(sub),list(map(sum,zip(*sub))))
    print(rows[0],len(rows))
    with (grid.ROOT/"meaning/first-loss.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text run cuts original same inner few many one added final".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
