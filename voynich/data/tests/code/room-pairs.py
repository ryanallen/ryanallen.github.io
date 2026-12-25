"""Compare otherwise similar lines one or two words apart in length.

    python tools/room-pairs.py sources/corpora SCRATCH

Generate the 24 ordinary separate-writer fakes with maker-pair.py first.
"""
from itertools import combinations
import csv
import importlib
from pathlib import Path
import statistics as st
import sys

room = importlib.import_module("maker-room")
grid = room.grid


def measure(page,extra):
    def values(line):
        return (st.mean(line),line[0],st.mean(line[1:-1]),line[-1],sum(line))
    out = []
    for (flag,a),(other,b) in combinations(page,2):
        if flag!=other or min(len(a),len(b))<3 or abs(len(a)-len(b))!=extra:
            continue
        a,b = sorted((a,b),key=len)
        out.append([y-x for x,y in zip(values(a),values(b))])
    if out:
        return len(out),[st.mean(c) for c in zip(*out)]


def summarize(label,name,pages,extra):
    matches = [r for p in pages if (r:=measure(p,extra))]
    vals = [st.mean(col) for col in zip(*(v for _,v in matches))]
    return [label,name,extra,len(matches),sum(n for n,v in matches),sum(v[0]<0 for n,v in matches),
            *[f"{x:.4f}" for x in vals]]


def main():
    assert measure([(0,[5,4,6]),(1,[3,3,3,3])],1) is None
    assert measure([(0,[5,4,6]),(0,[3,3,3,3])],1)==(1,[-2,-2,-1,-3,-3])
    folder = Path(sys.argv[2]).resolve()
    real,groups = room.source()
    flags = {r["locus"]:r["start"] for r in grid.read_voynich() if r["page"] in real}
    books = {"Voynich":real}
    for i in range(18800,18824):
        with (folder/f"pair-{i}-0.txt").open(encoding="utf8") as f:
            books[f"Fake {i}"] = room.parse(f,real)
    data = []
    for label,keys in groups.items():
        for extra in (1,2):
            block = []
            layout = {k:[l for l,(v,keep) in real[k].items() if keep and len(v)>=3
                         and all(l in g[k] and len(g[k][l][0])==len(v) for g in books.values())] for k in keys}
            for name,g in books.items():
                pages = [[(flags[l],g[k][l][0]) for l in layout[k]] for k in keys]
                block.append(summarize(label,name,pages,extra))
            print(block[0],room.np.mean([list(map(float,r[6:])) for r in block[1:]],axis=0))
            data.extend(block)
    for extra in (1,2):
        german = []
        for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
            name,pages = room.stack.german(path,True)
            if len(pages)>=10:
                block = [[(0,list(map(len,row))) for row in page] for page in pages]
                german.append(summarize("German",name,block,extra))
        print("German",extra,room.np.median([list(map(float,r[6:])) for r in german],axis=0))
        data.extend(german)
    with (grid.ROOT/"meaning/room-pairs.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("group book extra pages pairs shorter mean first middle last total".split())
        writer.writerows(data)


if __name__=="__main__":
    main()
