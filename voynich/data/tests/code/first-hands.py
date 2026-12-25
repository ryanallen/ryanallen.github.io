"""Do words used only to begin lines turn up in different hands?

    python tools/first-hands.py sources/corpora SCRATCH
"""
from collections import Counter
import csv
import importlib
from pathlib import Path
import sys
import grid

swap=importlib.import_module("first-swap")


def main():
    out=[]
    for tag,version,(by,freq) in swap.sources(Path(sys.argv[2])):
        data,use,seen,where=swap.prepare(by,freq)
        def writers(w):
            return {swap.hands[p] for p in where[w] if swap.hands[p].isdigit()}
        counts=Counter()
        for w in sorted(use):
            two=len(writers(w))>=2
            uncertain=any(not swap.hands[p].isdigit() for p in where[w])
            if two:
                counts["more"]+=1
                counts["morefirst"]+=int(w in seen)
                if w in seen and tag in ("IT","RF","ZL"):
                    print(tag,version,w,[(p,swap.hands[p]) for p in sorted(where[w])])
            elif uncertain:
                counts["unknown"]+=1
                counts["unknownfirst"]+=int(w in seen)
            else:
                counts["one"]+=1
                counts["onefirst"]+=int(w in seen)
        assert counts["one"]+counts["more"]+counts["unknown"]==len(use)
        out.append([tag,version,len(use),len(seen),*[counts[k] for k in
                   "more morefirst one onefirst unknown unknownfirst".split()]])
    for r in out[:6]:
        print(r,sum(a[5]>=r[5] for a in out[6:]),
              sum(a[4]>0 and r[4]*a[5]>=a[4]*r[5] for a in out[6:]))
    for g in (out[6::2],out[7::2]):
        print(len(g),min(r[4] for r in g),Counter(r[5] for r in g))
    with (grid.ROOT/"meaning/first-hands.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("source variant words first more morefirst one onefirst unclear unclearfirst".split())
        w.writerows(out)


if __name__=="__main__":
    main()
