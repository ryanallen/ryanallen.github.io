"""How often do typed copies disagree over a final r or s?

    python tools/rs-endings.py sources/corpora
"""
from collections import Counter
import csv
import importlib
import grid

readers = importlib.import_module("labels-readers")
PAIRS = ("rs","rl","sl","ry","sy","os","or")


def shared(original,other,unit,strict):
    result = []
    for k,r in original.items():
        if k not in other or r["unit"]!=unit or other[k]["unit"]!=unit:
            continue
        a,b = [grid.words_of(row["body"],False) for row in (r,other[k])]
        if len(a)!=len(b) or (unit=="L" and len(a)!=1):
            continue
        for i,(x,y) in enumerate(zip(a,b)):
            if not (x.isalpha() and y.isalpha() and len(x)>1 and x[:-1]==y[:-1]):
                continue
            if strict and ((i and a[i-1]!=b[i-1]) or (i+1<len(a) and a[i+1]!=b[i+1])):
                continue
            result.append((k,x[-1],y[-1]))
    return result


def row(name,kind,pair,items):
    a,b = pair
    c = Counter((x,y) for k,x,y in items)
    n = sum(v for (x,y),v in c.items() if x in pair)
    changed = sum(v for (x,y),v in c.items() if x in pair and x!=y)
    return [name,kind,pair,len(items),n,changed,c[a,b],c[b,a],
            len({k.split(".")[0] for k,x,y in items if x!=y and x in pair and y in pair})]


def main():
    keys = readers.t.DEV
    main = {r["locus"]:r for r in grid.read_voynich()
            if r["page"] in keys and not r["sequence"] and r["unit"] in ("P","L")}
    rows = []
    for name,file in [("Takahashi","IT2a-n.txt"),("Reference","RF1b-e.txt")]:
        other = {r["locus"]:r for r in readers.read(file,keys)}
        assert main["f89r2.5"]["body"]=="opcheor"
        for tag,unit,strict in [("Labels","L",False),("Paragraphs","P",False),
                                ("Neighbors agree","P",True)]:
            items = shared(main,other,unit,strict)
            for pair in PAIRS:
                rows.append(row(name,tag,pair,items))
            if unit=="L":
                print(name,[x for x in items if x[1]+x[2] in ("rs","sr")])
            print(*rows[-len(PAIRS):],sep="\n")
    with (grid.ROOT/"meaning/rs-endings.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy unit pair words either changed forward reverse pages".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
