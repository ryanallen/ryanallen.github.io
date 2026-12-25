"""Are the shared disagreements concentrated in one hand or word?

    python tools/rs-places.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import importlib
import random
import grid

same = importlib.import_module("rs-same")
rs = same.rs


def locations():
    keys = rs.readers.t.DEV
    other = [{r["locus"]:grid.words_of(r["body"],False) for r in rs.readers.read(f,keys)
              if r["unit"]=="P"} for f in ("IT2a-n.txt","RF1b-e.txt")]
    for r in grid.read_voynich():
        k = r["locus"]
        if r["unit"]!="P" or r["sequence"]:
            continue
        lines = [grid.words_of(r["body"],False)]+[d.get(k,[]) for d in other]
        if len(set(map(len,lines)))!=1:
            continue
        for i,(a,b,c) in enumerate(zip(*lines),1):
            if (all(len(w)>1 and w.isalpha() and w[-1] in "rs" for w in (a,b,c))
                    and a[:-1]==b[:-1]==c[:-1]):
                yield r["page"],k,i,r["hand"],a,b,c


def main():
    data = list(locations())
    found = [r for r in data if r[4]!=r[5]==r[6]]
    assert len(data)==1998 and len(found)==16
    print("pages",len({r[0] for r in found}),"words",len({r[4] for r in found}))
    print("last two",Counter(r[4][-2:] for r in found))
    print("hands",Counter(r[3] for r in found),Counter(r[3] for r in data))
    freq = Counter(r[4] for r in data)
    common = max((r[4] for r in found),key=lambda w:(freq[w],w))
    rng = random.Random(232)
    for omit in [None,common]:
        groups = defaultdict(list)
        for page,loc,i,h,a,b,c in data:
            if a!=omit:
                groups[page,a[-1]].append((a!=b,a!=c))
        print(omit,freq[omit],same.run("check",groups,rng))
    with (grid.ROOT/"meaning/rs-places.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("line place hand original other ending times".split())
        w.writerows([k,i,h,a,b,a[-2:],freq[a]] for p,k,i,h,a,b,c in sorted(found))


if __name__=="__main__":
    main()
