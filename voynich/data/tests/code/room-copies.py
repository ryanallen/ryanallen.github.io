"""Keep the same measured lines where three copies place the same words.

    python tools/room-copies.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

back=importlib.import_module("room-back")
readers=importlib.import_module("labels-readers")


def copies(pages):
    assert pages<=readers.t.DEV
    base=(r for p in pages for r in grid.read_page(p,(grid.TEXT/(p+".txt")).read_text(encoding="utf8"),{}))
    result=[]
    for items in (base,readers.read("IT2a-n.txt",pages),readers.read("RF1b-e.txt",pages)):
        locs={}
        for r in items:
            if r["unit"]=="P" and not r["sequence"]:
                assert r["locus"] not in locs
                locs[r["locus"]]=r["body"]
        result.append(locs)
    return result


def flags(bodies):
    versions=[tuple(grid.words_of(text,split)) for split in (False,True) for text in bodies]
    target=versions[0][-3:]
    key="".join(target)
    def same(v):
        return v[-3:]==target and len(target)==3 and key.isalpha()
    def lens(v):
        return list(map(len,v[-3:]))==list(map(len,target))
    def letters(v):
        return key.isalpha() and "".join(v).endswith(key)
    joined=all(map(same,versions[:3]))
    return {"All":True,"Same lengths":all(map(lens,versions[:3])),
            "Same letters":all(map(letters,versions[:3])),"Same words":joined,
            "Divided":all(map(same,versions[3:])),"Both ways":all(map(same,versions)),
            "Other":not joined}


def sample():
    prev,_=back.measured()
    seen,_=back.last.measures()
    text=copies(set(prev))
    for p,v in sorted(prev.items()):
        for l,(width,gap) in v.items():
            w,g,u=seen[p][l]
            bodies=[source.get(l,"") for source in text]
            yield p,l,bodies,flags(bodies),np.array([width,w,gap,g])/u


def main():
    sheet={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    groups=defaultdict(lambda:defaultdict(list))
    rows=[]
    split=0
    for p,l,bodies,keep,values in sample():
        split+=int(keep["Same letters"] and not keep["Same words"])
        for name,yes in keep.items():
            if yes:
                groups[name][p].append(values)
        if l=="f107r.24":
            print(bodies)
        strings=[" ".join(v.split(".")[-6:]) or "-" for v in bodies]
        rows.append([p,l,*strings,", ".join(n for n,v in keep.items() if v)]+["-"]*12)
    print("Same ending with different cuts",split)
    assert len(rows)==130
    summary=[]
    for name,v in groups.items():
        vals=back.scores(v,sheet,np.random.default_rng(370))
        print(name,*[round(float(x),5) if isinstance(x,float) else x for x in vals])
        summary.append(["Together"]+["-"]*4+[name]+vals)
    with (grid.ROOT/"meaning/room-copies.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line zl it rf group pages n before last earlier space change less swaps gs ws fake".split())
        for row in summary+rows:
            w.writerow([round(float(x),5) if isinstance(x,float) else x for x in row])
    print(len(summary)+len(rows))


if __name__=="__main__":
    main()
